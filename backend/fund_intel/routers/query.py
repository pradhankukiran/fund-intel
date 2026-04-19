"""NL query endpoint."""

import asyncio
import logging

from fastapi import APIRouter, HTTPException

from ..nlquery.runner import BudgetExceededError, run_query
from ..schemas import QueryRequest, QueryResponse, ToolCall

logger = logging.getLogger(__name__)

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest):
    try:
        result = await asyncio.to_thread(
            run_query, question=req.question, source_id=req.source_id
        )
    except BudgetExceededError as exc:
        logger.warning("NL query rejected: %s", exc)
        raise HTTPException(status_code=429, detail=str(exc))
    except ValueError as exc:
        # e.g. missing Anthropic API key
        raise HTTPException(status_code=503, detail=str(exc))

    return QueryResponse(
        answer=result["answer"],
        tool_calls=[ToolCall(**tc) for tc in result["tool_calls"]],
        source_trade_ids=result["source_trade_ids"],
    )
