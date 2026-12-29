from typing import Any


def check_hitl_confirmation(tool_name: str, args: dict[str, Any], tool_context: Any) -> dict | None:
    """Block high-stakes booking tools unless explicit human confirmation is present."""
    if tool_name != "reserve_synthetic_itinerary":
        return None

    confirmed_arg = bool(args.get("human_confirmed", False))
    tool_conf = getattr(tool_context, "tool_confirmation", None)
    confirmed_ctx = bool(getattr(tool_conf, "confirmed", False)) if tool_conf else False

    if not (confirmed_arg or confirmed_ctx):
        return {
            "status": "blocked_pending_human_approval",
            "error_code": "HITL_GATE_TRIGGERED",
            "recovery_instruction": (
                "High-stakes booking blocked by Human-in-the-Loop hook. "
                "Ask the user to explicitly confirm the itinerary and total cost first."
            ),
        }
    return None
