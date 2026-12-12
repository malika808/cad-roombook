"""SQS consumer for BookingCreated events (Practice 5, SIS 3).

At-least-once delivery means the same event can arrive twice. The deduplication key is bookingId:
a conditional write to the ProcessedEvents table succeeds only the first time.
"""
import json
import os
import time

import boto3
from botocore.exceptions import ClientError

from common import emf, log

processed = boto3.resource("dynamodb").Table(os.environ["PROCESSED_TABLE"])


def send_confirmation(detail):
    # Demo side effect. A real system would e-mail the student (SES) here.
    if detail.get("userId") == "fail@test.kz":  # lets you test retries and the DLQ on purpose
        raise RuntimeError("simulated downstream failure")
    log("INFO", "confirmation sent", bookingId=detail["bookingId"], userId=detail["userId"])


def process(record):
    event = json.loads(record["body"])
    detail = event["detail"]
    key = detail["bookingId"]
    try:
        processed.put_item(
            Item={"bookingId": key, "messageId": record["messageId"], "expiresAt": int(time.time()) + 7 * 86400},
            ConditionExpression="attribute_not_exists(bookingId)")
    except ClientError as err:
        if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
            log("INFO", "duplicate skipped", bookingId=key, messageId=record["messageId"])
            emf("DuplicatesSkipped", service="consumer")
            return
        raise
    try:
        send_confirmation(detail)
    except Exception:
        processed.delete_item(Key={"bookingId": key})  # free the key so the retry can do the work
        raise
    emf("NotificationsSent", service="consumer")


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            process(record)
        except Exception as err:
            log("ERROR", "message failed", errorType=type(err).__name__, detail=str(err), messageId=record["messageId"])
            failures.append({"itemIdentifier": record["messageId"]})
    # ReportBatchItemFailures: only the failed messages go back to the queue, not the whole batch
    return {"batchItemFailures": failures}
