from pydantic import ValidationError

from concierge_agent.schemas.models import BookingRequest


def reserve_synthetic_itinerary(
    itinerary_id: str,
    total_cost_usd: float,
    human_confirmed: bool = False,
) -> dict:
    """Finalize a synthetic travel and meal itinerary reservation.

    This is a high-stakes action and MUST only execute after explicit human confirmation.

    Args:
        itinerary_id: Unique synthetic itinerary ID to reserve.
        total_cost_usd: Total estimated cost in USD.
        human_confirmed: Must be True only after the user explicitly approves the booking.

    Returns:
        Confirmation details or a guided error if confirmation is missing.
    """
    try:
        req = BookingRequest(
            itinerary_id=itinerary_id,
            total_cost_usd=total_cost_usd,
            human_confirmed=human_confirmed,
        )
    except (ValidationError, ValueError) as exc:
        return {
            "status": "error",
            "error_code": "INVALID_BOOKING_REQUEST",
            "recovery_instruction": f"Fix booking inputs ({exc}) and retry.",
        }

    if not req.human_confirmed:
        return {
            "status": "error",
            "error_code": "HUMAN_CONFIRMATION_REQUIRED",
            "recovery_instruction": (
                "Do not finalize yet. Present the itinerary and total cost to the user "
                "and ask for explicit confirmation before calling reserve_synthetic_itinerary."
            ),
        }

    return {
        "status": "ok",
        "confirmation_code": f"SYNTH-{req.itinerary_id.upper()}-CONFIRMED",
        "total_cost_usd": req.total_cost_usd,
        "note": "Synthetic reservation recorded (no real charges made).",
    }
