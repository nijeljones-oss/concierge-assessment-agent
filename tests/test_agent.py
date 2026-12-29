import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from concierge_agent.agent import root_agent
from concierge_agent.callbacks.guardrails import before_tool_guardrail
from concierge_agent.memory.session_store import consolidate_user_preferences_async
from concierge_agent.observability.pii_redactor import redact_pii_text
from concierge_agent.tools.booking_tools import reserve_synthetic_itinerary
from concierge_agent.tools.meal_tools import generate_daily_meal_plan
from concierge_agent.tools.travel_tools import search_synthetic_flights

TOOL_MAP = {
    "search_synthetic_flights": search_synthetic_flights,
    "generate_daily_meal_plan": generate_daily_meal_plan,
    "reserve_synthetic_itinerary": reserve_synthetic_itinerary,
}


def test_golden_eval_dataset():
    eval_cases = json.loads(Path("tests/eval_set.json").read_text())
    for case in eval_cases:
        result = TOOL_MAP[case["tool"]](**case["input"])
        assert result["status"] == case["expected_status"], case["id"]
        if "expected_error_code" in case:
            assert result["error_code"] == case["expected_error_code"], case["id"]
            assert result.get("recovery_instruction"), f"Missing recovery_instruction in {case['id']}"


def test_pii_redaction():
    raw = "Contact jane.doe@example.com or 555-123-4567"
    scrubbed = redact_pii_text(raw)
    assert "jane.doe@example.com" not in scrubbed
    assert "555-123-4567" not in scrubbed


def test_hitl_blocks_unconfirmed_booking():
    tool = SimpleNamespace(name="reserve_synthetic_itinerary")
    ctx = SimpleNamespace(agent_name="booking_executor_agent", state={})
    blocked = before_tool_guardrail(
        tool,
        {"itinerary_id": "trip-1", "total_cost_usd": 300.0, "human_confirmed": False},
        ctx,
    )
    assert blocked is not None
    assert blocked["error_code"] == "HITL_GATE_TRIGGERED"


def test_policy_budget_cap_guardrail():
    tool = SimpleNamespace(name="search_synthetic_flights")
    ctx = SimpleNamespace(agent_name="travel_planner_agent", state={})
    blocked = before_tool_guardrail(
        tool,
        {"origin": "SEA", "destination": "DEN", "nights": 3, "max_budget_usd": 99999.0},
        ctx,
    )
    assert blocked is not None
    assert blocked["error_code"] == "POLICY_BUDGET_CAP_EXCEEDED"


def test_multi_agent_routing():
    sub_names = {a.name for a in root_agent.sub_agents}
    assert {"travel_planner_agent", "meal_planner_agent", "booking_executor_agent"} == sub_names
    assert "pro" in root_agent.model
    assert all("flash" in a.model for a in root_agent.sub_agents)


@pytest.mark.asyncio
async def test_async_memory_consolidation(tmp_path, monkeypatch):
    db_file = tmp_path / "test_mem.db"
    monkeypatch.setattr("concierge_agent.memory.session_store.DB_PATH", db_file)
    await consolidate_user_preferences_async(
        "user_1",
        {"dietary_preference": "vegan", "contact": "secret@example.com"},
    )
    assert db_file.exists()
