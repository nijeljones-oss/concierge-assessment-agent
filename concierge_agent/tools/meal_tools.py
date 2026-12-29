from pydantic import ValidationError

from concierge_agent.schemas.models import DayMealPlan, MealPlanInput, MealPlanResult


def generate_daily_meal_plan(
    dietary_preference: str,
    days: int,
    daily_calorie_target: int = 2000,
) -> dict:
    """Generate a synthetic multi-day meal plan and consolidated grocery list.

    Args:
        dietary_preference: One of "balanced", "vegan", "vegetarian", or "high_protein".
        days: Number of days to plan (1 to 7).
        daily_calorie_target: Target calories per day (1200 to 4000).

    Returns:
        A dictionary matching MealPlanResult with daily meals and grocery_summary,
        or guided recovery instructions on invalid inputs.
    """
    try:
        req = MealPlanInput(
            dietary_preference=dietary_preference.lower(),
            days=days,
            daily_calorie_target=daily_calorie_target,
        )
    except (ValidationError, ValueError, AttributeError) as exc:
        return MealPlanResult(
            status="error",
            error_code="INVALID_MEAL_PARAMS",
            recovery_instruction=(
                f"Invalid meal plan parameters ({exc}). Use dietary_preference in "
                "['balanced', 'vegan', 'vegetarian', 'high_protein'], days 1-7, calories 1200-4000."
            ),
        ).model_dump()

    menus = {
        "balanced": ("Oatmeal with berries", "Grilled chicken quinoa bowl", "Baked salmon with greens"),
        "vegan": ("Tofu scramble & sourdough", "Chickpea tahini wrap", "Lentil coconut curry"),
        "vegetarian": ("Greek yogurt parfait", "Caprese panini & soup", "Spinach ricotta pasta"),
        "high_protein": ("Egg white & turkey wrap", "Steak & black bean bowl", "Herb cod with edamame"),
    }
    b, l, d = menus[req.dietary_preference]
    plan = [
        DayMealPlan(day=day_idx, breakfast=b, lunch=l, dinner=d, estimated_calories=req.daily_calorie_target)
        for day_idx in range(1, req.days + 1)
    ]
    groceries = sorted({item.split()[0].lower() for meal in (b, l, d) for item in [meal]})
    return MealPlanResult(status="ok", plan=plan, grocery_summary=groceries).model_dump()
