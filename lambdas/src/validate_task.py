"""First step of the booking workflow. Checks the request again (never trust the caller)."""
from common import emf, log, validate


def handler(event, context):
    booking = validate(event)  # raises ValidationError -> Catch in the state machine
    booking["status"] = "CONFIRMED"
    log("INFO", "booking valid", bookingId=booking["bookingId"])
    emf("BookingsValidated", service="workflow")
    return booking
