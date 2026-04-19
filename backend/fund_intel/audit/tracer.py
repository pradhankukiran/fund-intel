"""Audit tracer: links every computed metric to source trade IDs."""

import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import ComputedMetric, Trade
from ..schemas import AuditTrail, TradeOut


class AuditTracer:
    """Records and retrieves audit trails for computed metrics."""

    @staticmethod
    async def record(
        db: AsyncSession,
        source_id: int,
        metric_name: str,
        metric_value: float,
        trade_ids: list[int],
        parameters: dict | None = None,
    ) -> ComputedMetric:
        metric = ComputedMetric(
            source_id=source_id,
            metric_name=metric_name,
            metric_value=metric_value,
            parameters=json.dumps(parameters) if parameters else None,
            source_trade_ids=json.dumps(trade_ids),
        )
        db.add(metric)
        await db.flush()
        return metric

    @staticmethod
    async def get_trail(db: AsyncSession, metric_id: int) -> AuditTrail | None:
        result = await db.execute(
            select(ComputedMetric).where(ComputedMetric.id == metric_id)
        )
        metric = result.scalar_one_or_none()
        if not metric:
            return None

        trade_ids = metric.trade_ids
        if trade_ids:
            result = await db.execute(
                select(Trade).where(Trade.id.in_(trade_ids)).order_by(Trade.open_time)
            )
            trades = [TradeOut.model_validate(t) for t in result.scalars().all()]
        else:
            trades = []

        return AuditTrail(
            metric_id=metric.id,
            metric_name=metric.metric_name,
            metric_value=metric.metric_value,
            parameters=json.loads(metric.parameters) if metric.parameters else None,
            computed_at=metric.computed_at or datetime.now(),
            source_trades=trades,
        )
