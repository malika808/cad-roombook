import importlib
import os
import sys
from datetime import datetime, timedelta, timezone

import boto3
import pytest
from moto import mock_aws

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

TOMORROW = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")


def make_client(env):
    for k in ("STORAGE", "TABLE_NAME", "PUBLISH_EVENTS"):
        os.environ.pop(k, None)
    os.environ.update(env)
    import app as app_module
    importlib.reload(app_module)
    return app_module.app.test_client()


def book(client, room="LIB-101", hour="10", user="malika@kbtu.kz"):
    return client.post("/api/bookings", json={"roomId": room, "slot": f"{TOMORROW}T{hour}", "userId": user})


def test_health_and_info():
    c = make_client({"STORAGE": "memory"})
    assert c.get("/health").json == {"status": "ok"}
    assert c.get("/api/info").json["storage"] == "memory"
    assert b"RoomBook" in c.get("/").data


def test_booking_and_double_booking_memory():
    c = make_client({"STORAGE": "memory"})
    r = book(c)
    assert r.status_code == 201 and r.json["bookingId"] == f"LIB-101#{TOMORROW}T10"
    assert r.headers["X-Correlation-Id"]
    assert book(c, user="other@kbtu.kz").status_code == 409
    items = c.get(f"/api/bookings?room=LIB-101&date={TOMORROW}").json["items"]
    assert len(items) == 1


@pytest.mark.parametrize("body,msg", [
    ({"roomId": "NOPE", "slot": "2030-01-01T10", "userId": "a@b.c"}, "unknown room"),
    ({"roomId": "LIB-101", "slot": "tomorrow", "userId": "a@b.c"}, "slot must"),
    ({"roomId": "LIB-101", "slot": "2030-01-01T23", "userId": "a@b.c"}, "open from"),
    ({"roomId": "LIB-101", "slot": "2020-01-01T10", "userId": "a@b.c"}, "past"),
    ({"roomId": "LIB-101", "slot": "2030-01-01T10", "userId": "nobody"}, "e-mail"),
])
def test_validation(body, msg):
    c = make_client({"STORAGE": "memory"})
    r = c.post("/api/bookings", json=body)
    assert r.status_code == 400 and msg in r.json["error"]


@mock_aws
def test_dynamodb_backend_with_gsi_and_event():
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    boto3.client("dynamodb").create_table(
        TableName="bookings", BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"} for n in ("roomId", "slot", "userId")],
        KeySchema=[{"AttributeName": "roomId", "KeyType": "HASH"}, {"AttributeName": "slot", "KeyType": "RANGE"}],
        GlobalSecondaryIndexes=[{"IndexName": "ByUser", "Projection": {"ProjectionType": "ALL"},
                                 "KeySchema": [{"AttributeName": "userId", "KeyType": "HASH"},
                                               {"AttributeName": "slot", "KeyType": "RANGE"}]}])
    c = make_client({"STORAGE": "dynamodb", "TABLE_NAME": "bookings", "PUBLISH_EVENTS": "1"})
    assert book(c).status_code == 201
    assert book(c, room="MAIN-305", hour="12").status_code == 201
    assert book(c, user="x@kbtu.kz").status_code == 409
    mine = c.get("/api/bookings?user=malika@kbtu.kz").json["items"]
    assert [b["roomId"] for b in mine] == ["LIB-101", "MAIN-305"]
