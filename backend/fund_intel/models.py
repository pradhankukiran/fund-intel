import json
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(50))  # mt5_html, csv, etc.
    sha256: Mapped[str] = mapped_column(String(64), unique=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    account_info: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON

    trades: Mapped[list["Trade"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    positions: Mapped[list["Position"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    daily_snapshots: Mapped[list["DailySnapshot"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    computed_metrics: Mapped[list["ComputedMetric"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class Trade(Base):
    __tablename__ = "trades"
    __table_args__ = (
        UniqueConstraint("source_id", "ticket", name="uq_trades_source_ticket"),
        Index("ix_trades_source_close_time", "source_id", "close_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("data_sources.id"), index=True)
    source_row: Mapped[int] = mapped_column(Integer)  # line number in original file
    ticket: Mapped[str] = mapped_column(String(50), index=True)
    symbol: Mapped[str] = mapped_column(String(50), index=True)
    asset_class: Mapped[str] = mapped_column(String(50))  # forex, index, commodity, crypto, stock
    direction: Mapped[str] = mapped_column(String(10))  # long, short
    volume: Mapped[float] = mapped_column(Float)
    open_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    close_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    open_price: Mapped[float] = mapped_column(Float)
    close_price: Mapped[float] = mapped_column(Float)
    commission: Mapped[float] = mapped_column(Float, default=0.0)
    swap: Mapped[float] = mapped_column(Float, default=0.0)
    profit: Mapped[float] = mapped_column(Float)
    strategy_tag: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    source: Mapped["DataSource"] = relationship(back_populates="trades")


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("data_sources.id"), index=True)
    ticket: Mapped[str] = mapped_column(String(50))
    symbol: Mapped[str] = mapped_column(String(50))
    asset_class: Mapped[str] = mapped_column(String(50), default="unknown")
    direction: Mapped[str] = mapped_column(String(10))
    volume: Mapped[float] = mapped_column(Float)
    open_time: Mapped[datetime] = mapped_column(DateTime)
    open_price: Mapped[float] = mapped_column(Float)
    current_price: Mapped[float] = mapped_column(Float)
    floating_pnl: Mapped[float] = mapped_column(Float)

    source: Mapped["DataSource"] = relationship(back_populates="positions")


class DailySnapshot(Base):
    __tablename__ = "daily_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("data_sources.id"), index=True)
    date: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    equity: Mapped[float] = mapped_column(Float)
    balance: Mapped[float] = mapped_column(Float)
    daily_pnl: Mapped[float] = mapped_column(Float, default=0.0)

    source: Mapped["DataSource"] = relationship(back_populates="daily_snapshots")


class ComputedMetric(Base):
    __tablename__ = "computed_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("data_sources.id"), index=True)
    metric_name: Mapped[str] = mapped_column(String(100), index=True)
    metric_value: Mapped[float] = mapped_column(Float)
    parameters: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    source_trade_ids: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # JSON array of trade IDs
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    source: Mapped["DataSource"] = relationship(back_populates="computed_metrics")

    @property
    def trade_ids(self) -> list[int]:
        return json.loads(self.source_trade_ids) if self.source_trade_ids else []


class StrategyTag(Base):
    __tablename__ = "strategy_tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(7), nullable=True)  # hex color
