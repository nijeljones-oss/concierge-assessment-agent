from google.adk.agents import LlmAgent

from concierge_agent.callbacks.guardrails import (
    after_tool_observer,
    before_model_guardrail,
    before_tool_guardrail,
)
from concierge_agent.config import DEFAULT_FLASH_MODEL, DEFAULT_PRO_MODEL
from concierge_agent.memory.session_store import after_agent_memory_hook
from concierge_agent.tools.booking_tools import reserve_synthetic_itinerary
from concierge_agent.tools.meal_tools import generate_daily_meal_plan
from concierge_agent.tools.travel_tools import search_synthetic_flights

travel_planner_agent = LlmAgent(
    name="travel_planner_agent",
    model=DEFAULT_FLASH_MODEL,
    description="Finds synthetic flight options within a user's budget.",
    instruction=(
        "You are a synthetic travel specialist. Use search_synthetic_flights to find options. "
        "If a tool returns an error with recovery_instruction, follow it and explain clearly."
    ),
    tools=[search_synthetic_flights],
    before_model_callback=before_model_guardrail,
    before_tool_callback=before_tool_guardrail,
    after_tool_callback=after_tool_observer,
)

meal_planner_agent = LlmAgent(
    name="meal_planner_agent",
    model=DEFAULT_FLASH_MODEL,
    description="Generates synthetic daily meal plans and grocery lists.",
    instruction=(
        "You are a synthetic nutrition & meal planning specialist. "
        "Use generate_daily_meal_plan and respect dietary preferences."
    ),
    tools=[generate_daily_meal_plan],
    before_model_callback=before_model_guardrail,
    before_tool_callback=before_tool_guardrail,
    after_tool_callback=after_tool_observer,
)

booking_executor_agent = LlmAgent(
    name="booking_executor_agent",
    model=DEFAULT_FLASH_MODEL,
    description="Executes final synthetic itinerary reservations after explicit user confirmation.",
    instruction=(
        "You handle final synthetic reservations. NEVER set human_confirmed=True unless "
        "the user has explicitly confirmed the exact itinerary and total cost in the conversation."
    ),
    tools=[reserve_synthetic_itinerary],
    before_model_callback=before_model_guardrail,
    before_tool_callback=before_tool_guardrail,
    after_tool_callback=after_tool_observer,
)

CONCIERGE_CONSTITUTION = """
You are the Synthetic Concierge Coordinator.
Constitution & Constraints:
1. Only plan strictly synthetic/toy travel and meal itineraries. Never request or store real payment info.
2. Delegate flight searches to travel_planner_agent, meal plans to meal_planner_agent, and bookings to booking_executor_agent.
3. Always verify total cost stays within the user's stated budget and policy cap.
4. Never finalize a booking without explicit human confirmation.
5. Before giving your final answer, perform a quick self-check that dietary needs, budget, and confirmation rules are satisfied.
"""

root_agent = LlmAgent(
    name="concierge_coordinator",
    model=DEFAULT_PRO_MODEL,
    description="Coordinates multi-day synthetic travel and meal planning.",
    instruction=CONCIERGE_CONSTITUTION.strip(),
    sub_agents=[travel_planner_agent, meal_planner_agent, booking_executor_agent],
    before_model_callback=before_model_guardrail,
    after_agent_callback=after_agent_memory_hook,
)

try:
    from google.adk.apps.app import App, EventsCompactionConfig

    app = App(
        name="concierge_assessment_agent",
        root_agent=root_agent,
        events_compaction_config=EventsCompactionConfig(
            compaction_interval=5,
            overlap_size=1,
        ),
    )
except ImportError:
    app = None
