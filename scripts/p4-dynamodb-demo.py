"""Practice 4: put items into the Bookings table and read them with Query only (table + GSI).
    python3 p4-dynamodb-demo.py <BookingsTableName>
"""
import sys
from datetime import date, timedelta

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(sys.argv[1])
d = (date.today() + timedelta(days=2)).isoformat()
rows = [("LIB-101", "10", "malika@kbtu.kz"), ("LIB-101", "11", "aruzhan@kbtu.kz"),
        ("LIB-101", "14", "malika@kbtu.kz"), ("MAIN-305", "09", "malika@kbtu.kz"),
        ("MAIN-305", "16", "dias@kbtu.kz")]
for room, hour, user in rows:
    slot = f"{d}T{hour}"
    try:
        table.put_item(Item={"roomId": room, "slot": slot, "userId": user, "bookingId": f"{room}#{slot}",
                             "status": "CONFIRMED"}, ConditionExpression="attribute_not_exists(slot)")
        print("put   ", room, slot, user)
    except ClientError as e:
        print("exists", room, slot, e.response["Error"]["Code"])

print("\n-- double booking is refused by a conditional write:")
try:
    table.put_item(Item={"roomId": "LIB-101", "slot": f"{d}T10", "userId": "other@kbtu.kz"},
                   ConditionExpression="attribute_not_exists(slot)")
except ClientError as e:
    print("  ", e.response["Error"]["Code"])

print(f"\n-- Access pattern 1: LIB-101 on {d}  (Query on the table)")
r = table.query(KeyConditionExpression=Key("roomId").eq("LIB-101") & Key("slot").begins_with(d),
                ReturnConsumedCapacity="TOTAL")
for i in r["Items"]:
    print("  ", i["slot"], i["userId"])
print("   consumed capacity:", r["ConsumedCapacity"]["CapacityUnits"], "RCU")

print("\n-- Access pattern 2: all bookings of malika@kbtu.kz  (Query on GSI ByUser)")
r = table.query(IndexName="ByUser", KeyConditionExpression=Key("userId").eq("malika@kbtu.kz"),
                ReturnConsumedCapacity="TOTAL")
for i in r["Items"]:
    print("  ", i["roomId"], i["slot"])
print("   consumed capacity:", r["ConsumedCapacity"]["CapacityUnits"], "RCU")

print("\n-- Access pattern 3: one booking  (GetItem)")
print("  ", table.get_item(Key={"roomId": "MAIN-305", "slot": f"{d}T16"}).get("Item"))
