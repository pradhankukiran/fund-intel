"""Audit endpoint: retrieve metric audit trail with source trades."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..audit.tracer import AuditTracer
from ..db import get_db
from ..schemas import AuditTrail

router = APIRouter(tags=["audit"])


@router.get("/audit/{metric_id}", response_model=AuditTrail)
async def get_audit_trail(
    metric_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve the audit trail for a computed metric.

    Returns the metric details along with all source trades that
    contributed to its computation.
    """
    trail = await AuditTracer.get_trail(db, metric_id)
    if trail is None:
        raise HTTPException(404, f"No computed metric found with id={metric_id}")
    return trail
