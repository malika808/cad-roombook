"""RoomBook - book a study room at the university for one hour.

The same code runs everywhere in the course:
  EC2 + Auto Scaling (Practice 2, SIS 1), RDS (Practice 4), ECS Fargate (Practice 6, SIS 3).
Configuration comes only from environment variables; there are no keys or passwords in the code.
"""
import json
import os
import socket
import time
import uuid
from datetime import datetime, timedelta, timezone

from flask import Flask, g, jsonify, render_template_string, request

import storage

ROOMS = ["LIB-101", "LIB-102", "MAIN-305", "TOLE-BI-420"]
OPEN_HOUR, CLOSE_HOUR = 8, 22
VERSION = os.environ.get("APP_VERSION", "dev")

app = Flask(__name__)
store = storage.from_env()
_events = None
_cloudwatch = None


# ---------- structured logging: one JSON object per line ----------
def log(level, msg, **fields):
    print(json.dumps({"ts": storage.now_iso(), "level": level, "msg": msg, "service": "roombook-api", **fields}),
          flush=True)


@app.before_request
def start_timer():
    g.start = time.perf_counter()
    g.correlation_id = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())


@app.after_request
def access_log(resp):
    if request.path != "/health":  # health checks every 10 s would only add noise and cost
        log("INFO", "request", method=request.method, route=request.url_rule.rule if request.url_rule else request.path,
            status=resp.status_code, latencyMs=round((time.perf_counter() - g.start) * 1000, 1),
            correlationId=g.correlation_id)
    resp.headers["X-Correlation-Id"] = g.correlation_id
    return resp


# ---------- optional integrations, switched on by environment variables ----------
def publish_booking_created(booking):
    """Domain event for Practice 5 / SIS 3. Consumers must be idempotent: the key is bookingId."""
    global _events
    if os.environ.get("PUBLISH_EVENTS") != "1":
        return
    import boto3

    _events = _events or boto3.client("events")
    resp = _events.put_events(Entries=[{
        "Source": "roombook.api",
        "DetailType": "BookingCreated",
        "Detail": json.dumps({**booking, "eventId": str(uuid.uuid4()), "correlationId": g.correlation_id}),
        "EventBusName": os.environ.get("EVENT_BUS_NAME", "default"),
    }])
    if resp.get("FailedEntryCount"):
        log("ERROR", "event not published", errorType="PutEventsFailed", bookingId=booking["bookingId"])


def put_metric(name, value=1):
    """Custom metric for Practice 8 / SIS 4 (namespace RoomBook, one dimension)."""
    global _cloudwatch
    if os.environ.get("METRICS_ENABLED") != "1":
        return
    import boto3

    _cloudwatch = _cloudwatch or boto3.client("cloudwatch")
    try:
        _cloudwatch.put_metric_data(Namespace="RoomBook", MetricData=[{
            "MetricName": name, "Value": value, "Unit": "Count",
            "Dimensions": [{"Name": "Service", "Value": "api"}]}])
    except Exception as err:  # a metric must never break a booking
        log("WARN", "metric not sent", errorType=type(err).__name__)


# ---------- validation ----------
def validate(data):
    room, slot, user = data.get("roomId"), data.get("slot"), (data.get("userId") or "").strip().lower()
    if room not in ROOMS:
        return None, "unknown room"
    try:
        start = datetime.strptime(slot or "", "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    except ValueError:
        return None, "slot must look like 2026-12-10T14"
    if not OPEN_HOUR <= start.hour < CLOSE_HOUR:
        return None, f"rooms are open from {OPEN_HOUR}:00 to {CLOSE_HOUR}:00"
    if start < datetime.now(timezone.utc) - timedelta(hours=1):
        return None, "slot is in the past"
    if "@" not in user:
        return None, "userId must be an e-mail"
    return {"roomId": room, "slot": slot, "userId": user}, None


# ---------- routes ----------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/info")
def info():
    """Shows which instance or task answered - useful to prove the load balancer spreads traffic."""
    return {"host": socket.gethostname(), "version": VERSION, "storage": store.name}


@app.get("/api/rooms")
def rooms():
    return {"rooms": ROOMS, "open": OPEN_HOUR, "close": CLOSE_HOUR}


@app.get("/api/bookings")
def list_bookings():
    room, date, user = request.args.get("room"), request.args.get("date"), request.args.get("user")
    if user:
        return {"items": store.list_by_user(user.lower())}
    if room and date:
        return {"items": store.list_by_room(room, date)}
    return {"error": "give ?room=&date= or ?user="}, 400


@app.post("/api/bookings")
def create_booking():
    booking, error = validate(request.get_json(silent=True) or {})
    if error:
        log("WARN", "validation failed", errorType="ValidationError", detail=error, correlationId=g.correlation_id)
        return {"error": error}, 400
    booking.update(bookingId=f"{booking['roomId']}#{booking['slot']}", createdAt=storage.now_iso(),
                   status="CONFIRMED")
    try:
        store.create(booking)
    except storage.Conflict:
        return {"error": "this room is already booked for that hour"}, 409
    publish_booking_created(booking)
    put_metric("BookingsCreated")
    log("INFO", "booking created", bookingId=booking["bookingId"], correlationId=g.correlation_id)
    return jsonify(booking), 201


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>RoomBook</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:40px auto;padding:0 16px;color:#1d2433}
input,select,button{font:inherit;padding:6px 8px;margin:4px 0}button{cursor:pointer}
.box{border:1px solid #d5dae3;border-radius:8px;padding:16px;margin:16px 0}small{color:#667085}</style></head>
<body><h1>RoomBook</h1><p>Book a KBTU study room for one hour.</p>
<div class="box"><form id="f">
<label>Room <select name="roomId">{% for r in rooms %}<option>{{r}}</option>{% endfor %}</select></label><br>
<label>Date <input type="date" name="date" required></label>
<label>Hour <input type="number" name="hour" min="8" max="21" value="10" required></label><br>
<label>E-mail <input type="email" name="userId" required></label><br>
<button>Book</button></form><p id="out"></p></div>
<small>Served by {{host}} · version {{version}} · storage {{storage}}</small>
<script>
document.getElementById('f').onsubmit = async e => {
  e.preventDefault(); const d = Object.fromEntries(new FormData(e.target));
  const slot = d.date + 'T' + String(d.hour).padStart(2, '0');
  const r = await fetch('/api/bookings', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({roomId: d.roomId, slot, userId: d.userId})});
  const j = await r.json(); document.getElementById('out').textContent = r.ok ? 'Booked: ' + j.bookingId : j.error;
};
</script></body></html>"""


@app.get("/")
def index():
    return render_template_string(PAGE, rooms=ROOMS, host=socket.gethostname(), version=VERSION, storage=store.name)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
