from typing import Literal

from pydantic import BaseModel, Field


class FlightSearchInput(BaseModel):
    origin: str = Field(..., min_length=3, max_length=3, description="3-letter IATA origin airport code, e.g. SEA")
    destination: str = Field(..., min_length=3, max_length=3, description="3-letter IATA destination airport code, e.g. DEN")
    nights: int = Field(..., ge=1, le=14, description="Number of nights for the synthetic trip")
    max_budget_usd: float = Field(..., gt=0, description="Maximum allowed travel budget in USD")


class FlightOption(BaseModel):
    carrier: str
    flight_number: str
    estimated_price_usd: float
    cabin: Literal["economy", "premium_economy"]


class FlightSearchResult(BaseModel):
    status: Literal["ok", "error"]
    options: list[FlightOption] = Field(default_factory=list)
    error_code: str | None = None
    recovery_instruction: str | None = None


class MealPlanInput(BaseModel):
    dietary_preference: Literal["balanced", "vegan", "vegetarian", "high_protein"] = Field(
        ..., description="Dietary style for the synthetic meal plan"
    )
    days: int = Field(..., ge=1, le=7, description="Number of days to plan meals for")
    daily_calorie_target: int = Field(2000, ge=1200, le=4000, description="Target daily calories")


class DayMealPlan(BaseModel):
    day: int
    breakfast: str
    lunch: str
    dinner: str
    estimated_calories: int


class MealPlanResult(BaseModel):
    status: Literal["ok", "error"]
    plan: list[DayMealPlan] = Field(default_factory=list)
    grocery_summary: list[str] = Field(default_factory=list)
    error_code: str | None = None
    recovery_instruction: str | None = None


class BookingRequest(BaseModel):
    itinerary_id: str = Field(..., description="Synthetic itinerary identifier")
    total_cost_usd: float = Field(..., gt=0, description="Total estimated cost in USD")
    human_confirmed: bool = Field(False, description="Must be True after explicit user approval")
