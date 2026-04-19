"""Tool-use loop orchestrator for NL queries.

Hardened against cost / latency risks:
  * Prompt caching on SYSTEM_PROMPT and TOOLS (cuts per-turn input tokens by ~2k)
  * httpx timeout on the Anthropic client
  * Exponential-backoff retry on 429 / 529
  * Per-day query budget (process-local; see roadmap for Redis-backed version)
  * source_id always injected when set by the caller (overrides any model guess)
  * source_trade_ids stripped from Claude-visible payload (kept for audit)
"""

import json
import logging
import threading
import time
from datetime import datetime, timezone

import httpx
from anthropic import Anthropic, APIStatusError

from ..config import settings
from .prompts import SYSTEM_PROMPT
from .tools import TOOL_MAP, TOOLS

logger = logging.getLogger(__name__)

_client: Anthropic | None = None

# Per-process daily budget counter. Resets at UTC midnight. Single-instance only —
# roadmap: move to Redis / DB for multi-instance deployments.
_budget_lock = threading.Lock()
_budget_date: str | None = None
_budget_count: int = 0

_MAX_ITERATIONS = 5
_RETRY_STATUSES = {429, 529}


class BudgetExceededError(RuntimeError):
    """Raised when the daily NL query budget has been hit."""


def _get_client() -> Anthropic:
    """Return a cached Anthropic client with sane timeouts."""
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise ValueError("FUND_INTEL_ANTHROPIC_API_KEY is not set")
        _client = Anthropic(
            api_key=settings.anthropic_api_key,
            timeout=httpx.Timeout(60.0, connect=10.0),
            max_retries=0,  # we retry ourselves with explicit backoff below
        )
    return _client


def _check_budget() -> None:
    """Bump the daily budget counter. Raise BudgetExceededError if over."""
    global _budget_date, _budget_count
    today = datetime.now(timezone.utc).date().isoformat()
    with _budget_lock:
        if _budget_date != today:
            _budget_date = today
            _budget_count = 0
        if _budget_count >= settings.max_nl_queries_per_day:
            raise BudgetExceededError(
                f"Daily NL query budget ({settings.max_nl_queries_per_day}) reached. "
                "Resets at UTC midnight."
            )
        _budget_count += 1


def _call_with_retry(client: Anthropic, **kwargs):
    """Call client.messages.create with exponential backoff on 429 / 529."""
    last: Exception | None = None
    for attempt in range(3):
        try:
            return client.messages.create(**kwargs)
        except APIStatusError as exc:
            if exc.status_code in _RETRY_STATUSES and attempt < 2:
                wait = 2 ** (attempt + 1)  # 2s, 4s
                logger.warning(
                    "Anthropic %s on attempt %d; retrying in %ds",
                    exc.status_code,
                    attempt + 1,
                    wait,
                )
                time.sleep(wait)
                last = exc
                continue
            raise
    assert last is not None  # unreachable
    raise last


def _cached_system_blocks() -> list[dict]:
    """Build the cached system-prompt block for the Anthropic messages API."""
    return [
        {
            "type": "text",
            "text": SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }
    ]


def _cached_tools() -> list[dict]:
    """Attach cache_control to the last tool so all tool definitions get cached."""
    tools = [dict(t) for t in TOOLS]
    if tools:
        tools[-1] = {**tools[-1], "cache_control": {"type": "ephemeral"}}
    return tools


def _redacted_for_claude(result: dict) -> dict:
    """Strip the large audit-only `source_trade_ids` array before sending to Claude."""
    return {k: v for k, v in result.items() if k != "source_trade_ids"}


def run_query(question: str, source_id: int | None = None) -> dict:
    """Run a natural-language query through the Claude tool-use loop.

    Returns a dict with: ``answer`` (str), ``tool_calls`` (list),
    ``source_trade_ids`` (list[int] deduped).
    """
    _check_budget()
    client = _get_client()

    messages: list[dict] = [{"role": "user", "content": question}]
    if source_id is not None:
        messages[0]["content"] = (
            f"[Context: analyzing data source #{source_id}]\n\n{question}"
        )

    all_tool_calls: list[dict] = []
    all_trade_ids: list[int] = []

    for _ in range(_MAX_ITERATIONS):
        response = _call_with_retry(
            client,
            model=settings.anthropic_model,
            max_tokens=settings.anthropic_max_tokens,
            system=_cached_system_blocks(),
            tools=_cached_tools(),
            messages=messages,
        )

        if response.stop_reason != "tool_use":
            answer = "".join(
                getattr(block, "text", "") for block in response.content
            )
            return {
                "answer": answer,
                "tool_calls": all_tool_calls,
                "source_trade_ids": list(dict.fromkeys(all_trade_ids)),
            }

        assistant_content = response.content
        tool_results: list[dict] = []

        for block in assistant_content:
            if block.type != "tool_use":
                continue

            tool_name = block.name
            tool_input = dict(block.input)

            # Caller's source_id always wins.
            if source_id is not None:
                tool_input["source_id"] = source_id

            handler = TOOL_MAP.get(tool_name)
            if handler is None:
                result: dict = {"error": f"Unknown tool: {tool_name}"}
            else:
                try:
                    result = handler(**tool_input)
                except Exception as exc:  # fed back to Claude so it can recover
                    logger.warning(
                        "Tool handler %s raised %s", tool_name, exc, exc_info=True
                    )
                    result = {"error": str(exc)}

            if isinstance(result, dict) and "source_trade_ids" in result:
                all_trade_ids.extend(result["source_trade_ids"])

            all_tool_calls.append(
                {"tool_name": tool_name, "input": tool_input, "result": result}
            )

            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(_redacted_for_claude(result), default=str),
                }
            )

        if not tool_results:
            break

        messages.append({"role": "assistant", "content": assistant_content})
        messages.append({"role": "user", "content": tool_results})

    return {
        "answer": "I couldn't fully answer your question within the allowed iterations.",
        "tool_calls": all_tool_calls,
        "source_trade_ids": list(dict.fromkeys(all_trade_ids)),
    }
