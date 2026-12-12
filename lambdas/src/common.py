"""Shared helpers for all RoomBook Lambda functions (structured logs, EMF metrics, validation)."""
import json
import time
from datetime import datetime, timedelta, timezone

ROOMS = ["LIB-101", "LIB-102", "MAIN-305", "TOLE-BI-420"]
OPEN_HOUR, CLOSE_HOUR = 8, 22


class ValidationError(Exception):
    """Step Functions sees the class name as the error name and routes it with Catch."""


def log(level, msg, **fields):
    # One JSON object per line: Logs Insights can filter on every field. Never log the whole event:
    # an API Gateway event carries the Authorization header.
    print(json.dumps({"level": level, "msg": msg, **fields}, default=str))


def emf(metric, value=1, service="roombook"):
    """CloudWatch Embedded Metric Format: Lambda turns this log line into a custom metric, no API call."""
    print(json.dumps({
        "_aws": {"Timestamp": int(time.time() * 1000), "CloudWatchMetrics": [{
            "Namespace": "RoomBook", "Dimensions": [["Service"]],
            "Metrics": [{"Name": metric, "Unit": "Count"}]}]},
        "Service": service, metric: value}))


def validate(data):
    room, slot, user = data.get("roomId"), data.get("slot"), (data.get("userId") or "").strip().lower()
    if room not in ROOMS:
        raise ValidationError("unknown room")
    try:
        start = datetime.strptime(slot or "", "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValidationError("slot must look like 2026-12-10T14") from None
    if not OPEN_HOUR <= start.hour < CLOSE_HOUR:
        raise ValidationError(f"rooms are open from {OPEN_HOUR}:00 to {CLOSE_HOUR}:00")
    if start < datetime.now(timezone.utc) - timedelta(hours=1):
        raise ValidationError("slot is in the past")
    if "@" not in user:
        raise ValidationError("userId must be an e-mail")
    return {"roomId": room, "slot": slot, "userId": user, "bookingId": f"{room}#{slot}"}
