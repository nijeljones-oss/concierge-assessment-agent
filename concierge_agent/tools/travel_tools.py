from pydantic import ValidationError

from concierge_agent.schemas.models import (
    FlightOption,
    FlightSearchInput,
    FlightSearchResult,
)


def search_synthetic_flights(
    origin: str,
    destination: str,
    nights: int,
    max_budget_usd: float,
) -> dict:
    """Search synthetic round-trip flight options for a weekend or multi-day trip.

    Args:
        origin: 3-letter IATA origin airport code (e.g., "SEA").
        destination: 3-letter IATA destination airport code (e.g., "DEN").
        nights: Number of nights for the trip (1 to 14).
        max_budget_usd: Maximum allowed budget in USD for flights.

    Returns:
        A dictionary matching FlightSearchResult with status, flight options,
        or guided recovery instructions if validation or budget checks fail.
    """
    try:
        req = FlightSearchInput(
            origin=origin.upper(),
            destination=destination.upper(),
            nights=nights,
            max_budget_usd=max_budget_usd,
        )
    except (ValidationError, ValueError, AttributeError) as exc:
        return FlightSearchResult(
            status="error",
            error_code="INVALID_FLIGHT_PARAMS",
            recovery_instruction=(
                f"Fix parameters ({exc}). Use 3-letter IATA codes, 1-14 nights, and positive budget."
            ),
        ).model_dump()

    if req.origin == req.destination:
        return FlightSearchResult(
            status="error",
            error_code="SAME_ORIGIN_DESTINATION",
            recovery_instruction="Origin and destination must differ. Ask the user for a different destination.",
        ).model_dump()

    synthetic_catalog = [
        FlightOption(carrier="Cascade Air (Synthetic)", flight_number="CA-104", estimated_price_usd=280.0, cabin="economy"),
        FlightOption(carrier="Summit Jet (Synthetic)", flight_number="SJ-220", estimated_price_usd=440.0, cabin="premium_economy"),
    ]
    affordable = [opt for opt in synthetic_catalog if opt.estimated_price_usd <= req.max_budget_usd]

    if not affordable:
        return FlightSearchResult(
            status="error",
            error_code="BUDGET_EXCEEDED",
            recovery_instruction=(
                f"All synthetic flights exceed ${req.max_budget_usd:.2f}. "
                "Increase max_budget_usd to at least $280.00 or suggest a closer destination."
            ),
        ).model_dump()

    return FlightSearchResult(status="ok", options=affordable).model_dump()
