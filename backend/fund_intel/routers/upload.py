"""Upload endpoints: accept MT5 HTML or CSV files, parse, and store."""

import hashlib
import json
import logging
from pathlib import Path, PurePosixPath

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..models import DataSource, DailySnapshot, Position, Trade
from ..parsers.base import ParseError
from ..parsers.csv_generic import CsvParser
from ..parsers.mt5_html import MT5HtmlParser
from ..parsers.normalizer import infer_asset_class, normalize_direction
from ..ratelimit import limiter
from ..schemas import StrategyTagRequest, TradeOut, UploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["upload"])

PARSERS = {
    "html": MT5HtmlParser(),
    "htm": MT5HtmlParser(),
    "csv": CsvParser(),
    "tsv": CsvParser(),
}


@router.post("/upload", response_model=UploadResponse)
@limiter.limit("10/minute")
async def upload_file(request: Request, file: UploadFile, db: AsyncSession = Depends(get_db)):
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    parser = PARSERS.get(ext)
    if not parser:
        raise HTTPException(400, f"Unsupported file type: .{ext}")

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb}MB",
        )

    sha256 = hashlib.sha256(content).hexdigest()

    # Check for duplicate
    existing = await db.execute(select(DataSource).where(DataSource.sha256 == sha256))
    if existing.scalar_one_or_none():
        raise HTTPException(409, "This file has already been uploaded")

    # Parse BEFORE writing anything. Parse failure must not leave orphan files on disk.
    text = content.decode("utf-8", errors="replace")
    try:
        result = parser.parse(text, file.filename)
    except ParseError as e:
        logger.warning("parser rejected %s: %s", file.filename, e)
        raise HTTPException(status_code=422, detail=f"Failed to parse file: {e}")
    except Exception:
        logger.exception("unexpected parser failure for %s", file.filename)
        raise HTTPException(status_code=422, detail="Failed to parse file")

    # All rows persist in one transaction; if anything fails nothing lands.
    source = DataSource(
        filename=file.filename,
        file_type=ext,
        sha256=sha256,
        account_info=json.dumps(result.account_info) if result.account_info else None,
    )
    db.add(source)
    await db.flush()

    for t in result.trades:
        db.add(
            Trade(
                source_id=source.id,
                source_row=t.get("source_row", 0),
                ticket=str(t["ticket"]),
                symbol=t["symbol"],
                asset_class=infer_asset_class(t["symbol"]),
                direction=normalize_direction(t["direction"]),
                volume=float(t["volume"]),
                open_time=t["open_time"],
                close_time=t["close_time"],
                open_price=float(t["open_price"]),
                close_price=float(t["close_price"]),
                commission=float(t.get("commission", 0)),
                swap=float(t.get("swap", 0)),
                profit=float(t["profit"]),
            )
        )

    for p in result.positions:
        db.add(
            Position(
                source_id=source.id,
                ticket=str(p["ticket"]),
                symbol=p["symbol"],
                asset_class=infer_asset_class(p["symbol"]),
                direction=normalize_direction(p["direction"]),
                volume=float(p["volume"]),
                open_time=p["open_time"],
                open_price=float(p["open_price"]),
                current_price=float(p.get("current_price", p["open_price"])),
                floating_pnl=float(p.get("floating_pnl", 0)),
            )
        )

    for s in result.snapshots:
        db.add(
            DailySnapshot(
                source_id=source.id,
                date=s["date"],
                equity=float(s["equity"]),
                balance=float(s["balance"]),
                daily_pnl=float(s.get("daily_pnl", 0)),
            )
        )

    await db.commit()

    # Only after the DB is durable do we write the raw file to disk.
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = PurePosixPath(file.filename).name  # strips directory components
    file_path = upload_dir / f"{sha256}_{safe_name}"
    try:
        file_path.write_bytes(content)
    except OSError:
        logger.exception("failed to write upload file to %s (DB already committed)", file_path)

    # Date range
    date_range = None
    if result.trades:
        dates = [t["open_time"] for t in result.trades]
        date_range = (
            min(dates).strftime("%Y-%m-%d"),
            max(t["close_time"] for t in result.trades).strftime("%Y-%m-%d"),
        )

    return UploadResponse(
        source_id=source.id,
        filename=file.filename,
        trade_count=len(result.trades),
        position_count=len(result.positions),
        snapshot_count=len(result.snapshots),
        date_range=date_range,
    )


@router.post("/upload/tag-strategy")
@limiter.limit("30/minute")
async def tag_strategy(
    request: Request, req: StrategyTagRequest, db: AsyncSession = Depends(get_db)
) -> dict:
    result = await db.execute(select(Trade).where(Trade.id.in_(req.trade_ids)))
    trades = result.scalars().all()
    if not trades:
        raise HTTPException(404, "No trades found with given IDs")
    for trade in trades:
        trade.strategy_tag = req.strategy
    await db.commit()
    return {"updated": len(trades)}


@router.get("/sources")
async def list_sources(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    result = await db.execute(
        select(DataSource)
        .order_by(DataSource.uploaded_at.desc())
        .offset(offset)
        .limit(limit)
    )
    sources = result.scalars().all()
    return [
        {
            "id": s.id,
            "filename": s.filename,
            "file_type": s.file_type,
            "uploaded_at": s.uploaded_at.isoformat() if s.uploaded_at else None,
        }
        for s in sources
    ]


@router.get("/trades", response_model=list[TradeOut])
async def list_trades(
    source_id: int | None = None,
    symbol: str | None = None,
    strategy: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    q = select(Trade).order_by(Trade.close_time.desc())
    if source_id is not None:
        q = q.where(Trade.source_id == source_id)
    if symbol:
        q = q.where(Trade.symbol == symbol)
    if strategy:
        q = q.where(Trade.strategy_tag == strategy)
    result = await db.execute(q.offset(offset).limit(limit))
    return [TradeOut.model_validate(t) for t in result.scalars().all()]
