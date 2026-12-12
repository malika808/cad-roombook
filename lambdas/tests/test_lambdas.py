import importlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import boto3
import pytest
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
TOMORROW = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")


def make_tables():
    ddb = boto3.client("dynamodb")
    ddb.create_table(
        TableName="bookings", BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"} for n in ("roomId", "slot", "userId")],
        KeySchema=[{"AttributeName": "roomId", "KeyType": "HASH"}, {"AttributeName": "slot", "KeyType": "RANGE"}],
        GlobalSecondaryIndexes=[{"IndexName": "ByUser", "Projection": {"ProjectionType": "ALL"},
                                 "KeySchema": [{"AttributeName": "userId", "KeyType": "HASH"},
                                               {"AttributeName": "slot", "KeyType": "RANGE"}]}])
    ddb.create_table(TableName="processed", BillingMode="PAY_PER_REQUEST",
                     AttributeDefinitions=[{"AttributeName": "bookingId", "AttributeType": "S"}],
                     KeySchema=[{"AttributeName": "bookingId", "KeyType": "HASH"}])


def test_validate_task():
    import validate_task
    from common import ValidationError
    out = validate_task.handler({"roomId": "LIB-101", "slot": f"{TOMORROW}T09", "userId": "A@kbtu.kz"}, None)
    assert out["bookingId"] == f"LIB-101#{TOMORROW}T09" and out["userId"] == "a@kbtu.kz"
    with pytest.raises(ValidationError):
        validate_task.handler({"roomId": "LIB-101", "slot": f"{TOMORROW}T23", "userId": "a@kbtu.kz"}, None)


@mock_aws
def test_api_post_is_idempotent_and_get_uses_query():
    make_tables()
    role = boto3.client("iam").create_role(RoleName="r", AssumeRolePolicyDocument="{}")["Role"]["Arn"]
    sm = boto3.client("stepfunctions").create_state_machine(
        name="sm", roleArn=role, definition=json.dumps({"StartAt": "P", "States": {"P": {"Type": "Pass", "End": True}}}))
    os.environ.update(TABLE_NAME="bookings", STATE_MACHINE_ARN=sm["stateMachineArn"])
    import api
    importlib.reload(api)
    body = json.dumps({"roomId": "LIB-101", "slot": f"{TOMORROW}T10", "userId": "s@kbtu.kz"})
    ev = {"routeKey": "POST /bookings", "body": body, "requestContext": {"requestId": "1"}}
    assert api.handler(ev, None)["statusCode"] == 202
    assert api.handler(ev, None)["statusCode"] == 202  # client retry: same answer
    runs = boto3.client("stepfunctions").list_executions(stateMachineArn=sm["stateMachineArn"])["executions"]
    assert len(runs) == 1
    bad = dict(ev, body=json.dumps({"roomId": "X"}))
    assert api.handler(bad, None)["statusCode"] == 400
    boto3.resource("dynamodb").Table("bookings").put_item(
        Item={"roomId": "LIB-101", "slot": f"{TOMORROW}T10", "userId": "s@kbtu.kz"})
    r = api.handler({"routeKey": "GET /bookings", "queryStringParameters": {"user": "S@kbtu.kz"}}, None)
    assert len(json.loads(r["body"])["items"]) == 1
    r = api.handler({"routeKey": "GET /bookings/{roomId}/{slot}",
                     "pathParameters": {"roomId": "LIB-101", "slot": f"{TOMORROW}T11"}}, None)
    assert r["statusCode"] == 404


def sqs_record(msg_id, user="s@kbtu.kz"):
    detail = {"bookingId": f"LIB-101#{TOMORROW}T10", "userId": user}
    return {"messageId": msg_id, "body": json.dumps({"detail-type": "BookingCreated", "detail": detail})}


@mock_aws
def test_consumer_skips_duplicates_and_reports_failures(capsys):
    make_tables()
    os.environ["PROCESSED_TABLE"] = "processed"
    import consumer
    importlib.reload(consumer)
    # same event delivered twice -> only one confirmation
    out = consumer.handler({"Records": [sqs_record("m1"), sqs_record("m2")]}, None)
    assert out == {"batchItemFailures": []}
    logs = capsys.readouterr().out
    assert logs.count("confirmation sent") == 1 and "duplicate skipped" in logs
    # failing message is reported alone, and its key is released for the retry
    boto3.resource("dynamodb").Table("processed").delete_item(Key={"bookingId": f"LIB-101#{TOMORROW}T10"})
    out = consumer.handler({"Records": [sqs_record("m3", user="fail@test.kz")]}, None)
    assert out == {"batchItemFailures": [{"itemIdentifier": "m3"}]}
    assert "Item" not in boto3.resource("dynamodb").Table("processed").get_item(
        Key={"bookingId": f"LIB-101#{TOMORROW}T10"})
