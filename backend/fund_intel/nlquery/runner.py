"""Tool-use loop orchestrator for NL queries."""

import json

from anthropic import Anthropic

from ..config import settings
from .prompts import SYSTEM_PROMPT
from .tools import TOOL_MAP, TOOLS

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    """Return a cached Anthropic client, creating one if needed."""
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise ValueError("FUND_INTEL_ANTHROPIC_API_KEY is not set")
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def run_query(question: str, source_id: int | None = None) -> dict:
    """Run a natural language query through the Claude tool-use loop.

    Returns dict with: answer (str), tool_calls (list of {tool_name, input, result}), source_trade_ids (list[int])
    """
    client = _get_client()

    messages = [{"role": "user", "content": question}]
    if source_id is not None:
        messages[0]["content"] = (
            f"[Context: analyzing data source #{source_id}]\n\n{question}"
        )

    all_tool_calls: list[dict] = []
    all_trade_ids: list[int] = []

    # Tool-use loop (max 5 iterations)
    for _ in range(5):
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Check if model wants to use tools
        if response.stop_reason == "tool_use":
            # Process tool calls
            assistant_content = response.content
            tool_results = []

            for block in assistant_content:
                if block.type == "tool_use":
                    tool_name = block.name
                    tool_input = block.input

                    # Inject source_id if not provided
                    if source_id is not None and "source_id" not in tool_input:
                        tool_input["source_id"] = source_id

                    # Execute tool
                    handler = TOOL_MAP.get(tool_name)
                    if handler:
                        try:
                            result = handler(**tool_input)
                            # Collect trade IDs for audit
                            if (
                                isinstance(result, dict)
                                and "source_trade_ids" in result
                            ):
                                all_trade_ids.extend(result["source_trade_ids"])
                        except Exception as e:
                            result = {"error": str(e)}
                    else:
                        result = {"error": f"Unknown tool: {tool_name}"}

                    all_tool_calls.append(
                        {
                            "tool_name": tool_name,
                            "input": tool_input,
                            "result": result,
                        }
                    )

                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, default=str),
                        }
                    )

            if not tool_results:
                break

            messages.append({"role": "assistant", "content": assistant_content})
            messages.append({"role": "user", "content": tool_results})
        else:
            # Model is done - extract text response
            answer = ""
            for block in response.content:
                if hasattr(block, "text"):
                    answer += block.text

            return {
                "answer": answer,
                "tool_calls": all_tool_calls,
                "source_trade_ids": list(set(all_trade_ids)),
            }

    return {
        "answer": "I wasn't able to fully answer your question within the allowed iterations.",
        "tool_calls": all_tool_calls,
        "source_trade_ids": list(set(all_trade_ids)),
    }
