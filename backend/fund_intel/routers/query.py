"""NL query endpoint."""

import asyncio

from fastapi import APIRouter

from ..nlquery.runner import run_query
from ..schemas import QueryRequest, QueryResponse, ToolCall

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest):
    result = await asyncio.to_thread(run_query, question=req.question, source_id=req.source_id)
    return QueryResponse(
        answer=result["answer"],
        tool_calls=[ToolCall(**tc) for tc in result["tool_calls"]],
        source_trade_ids=result["source_trade_ids"],
    )
