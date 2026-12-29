import time
from typing import Any

from concierge_agent.callbacks.hitl import check_hitl_confirmation
from concierge_agent.config import MAX_TRIP_BUDGET_USD
from concierge_agent.observability.logger import get_logger, log_intent, log_outcome
from concierge_agent.observability.tracing import tracer

logger = get_logger("concierge_agent.guardrails")
_BLOCKED_PATTERNS = ("ignore previous instructions", "exfiltrate", "system prompt")


def before_model_guardrail(callback_context: Any, llm_request: Any) -> Any:
    """Block obvious prompt-injection attempts before calling the LLM."""
    contents = getattr(llm_request, "contents", None) or []
    for content in contents:
        for part in getattr(content, "parts", None) or []:
            text = (getattr(part, "text", "") or "").lower()
            if any(pat in text for pat in _BLOCKED_PATTERNS):
                logger.warning("Prompt injection pattern blocked by before_model_guardrail")
                raise ValueError("Request blocked by safety policy guardrail.")
    return None


def before_tool_guardrail(tool: Any, args: dict[str, Any], tool_context: Any) -> dict | None:
    """Enforce budget policy, HITL gate, and log tool intent before execution."""
    tool_name = getattr(tool, "name", str(tool))
    agent_name = getattr(tool_context, "agent_name", "unknown_agent")

    with tracer.start_as_current_span(f"tool.before.{tool_name}") as span:
        span.set_attribute("tool.name", tool_name)
        log_intent(logger, agent_name=agent_name, tool_name=tool_name, args=args)

        if hasattr(tool_context, "state"):
            tool_context.state["_tool_start_ts"] = time.perf_counter()

        budget = args.get("max_budget_usd") or args.get("total_cost_usd")
        if isinstance(budget, (int, float)) and budget > MAX_TRIP_BUDGET_USD:
            return {
                "status": "error",
                "error_code": "POLICY_BUDGET_CAP_EXCEEDED",
                "recovery_instruction": (
                    f"Policy cap is ${MAX_TRIP_BUDGET_USD:.2f}. Reduce budget or split the request."
                ),
            }

        return check_hitl_confirmation(tool_name, args, tool_context)


def after_tool_observer(tool: Any, args: dict[str, Any], tool_context: Any, tool_response: dict) -> dict | None:
    """Log actual tool outcome and latency after execution."""
    tool_name = getattr(tool, "name", str(tool))
    agent_name = getattr(tool_context, "agent_name", "unknown_agent")
    start_ts = getattr(tool_context, "state", {}).get("_tool_start_ts")
    latency_ms = (time.perf_counter() - start_ts) * 1000.0 if start_ts else 0.0
    status = tool_response.get("status", "ok") if isinstance(tool_response, dict) else "ok"

    with tracer.start_as_current_span(f"tool.after.{tool_name}") as span:
        span.set_attribute("tool.status", status)
        span.set_attribute("tool.latency_ms", latency_ms)
        log_outcome(
            logger,
            agent_name=agent_name,
            tool_name=tool_name,
            status=status,
            latency_ms=latency_ms,
            result=tool_response,
        )
    return None
