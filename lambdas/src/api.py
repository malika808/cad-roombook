"""HTTP API handler (SIS 2). One function serves the small set of routes of this API.

POST /bookings starts the Step Functions workflow; the execution name is the bookingId, so a client
that retries after a timeout cannot create a second booking (idempotency key = bookingId).
"""
import json
import os

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from common import ROOMS, ValidationError, emf, log, validate

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
sfn = boto3.client("stepfunctions")


def reply(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body, default=str)}


def query_all(**kwargs):
    items = []
    while True:
        page = table.query(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def handler(event, context):
    route = event.get("routeKey", "")
    params = event.get("queryStringParameters") or {}
    request_id = event.get("requestContext", {}).get("requestId")
    log("INFO", "request", route=route, requestId=request_id)

    if route == "GET /rooms":
        return reply(200, {"rooms": ROOMS})

    if route == "GET /bookings":
        if params.get("user"):
            items = query_all(IndexName="ByUser", KeyConditionExpression=Key("userId").eq(params["user"].lower()))
        elif params.get("room") and params.get("date"):
            items = query_all(KeyConditionExpression=Key("roomId").eq(params["room"]) & Key("slot").begins_with(params["date"]))
        else:
            return reply(400, {"error": "give ?room=&date= or ?user="})
        return reply(200, {"items": items})

    if route == "GET /bookings/{roomId}/{slot}":
        p = event["pathParameters"]
        item = table.get_item(Key={"roomId": p["roomId"], "slot": p["slot"]}).get("Item")
        return reply(200, item) if item else reply(404, {"error": "not found (yet)"})

    if route == "POST /bookings":
        try:
            booking = validate(json.loads(event.get("body") or "{}"))
        except (ValidationError, json.JSONDecodeError) as err:
            log("WARN", "validation failed", errorType="ValidationError", detail=str(err), requestId=request_id)
            return reply(400, {"error": str(err)})
        name = booking["bookingId"].replace("#", "_")
        try:
            run = sfn.start_execution(stateMachineArn=os.environ["STATE_MACHINE_ARN"], name=name,
                                      input=json.dumps(booking))
            arn = run["executionArn"]
        except ClientError as err:
            if err.response["Error"]["Code"] != "ExecutionAlreadyExists":
                raise
            arn = None  # same bookingId already requested: answer the same way, create nothing new
        emf("BookingRequests")
        log("INFO", "booking requested", bookingId=booking["bookingId"], requestId=request_id)
        return reply(202, {"bookingId": booking["bookingId"], "executionArn": arn, "status": "PROCESSING"})

    return reply(404, {"error": "no such route"})
