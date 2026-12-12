"""Storage backends for RoomBook.

Every backend stores one booking per (roomId, slot). A second booking for the
same room and hour is refused, so double booking is impossible by design.

STORAGE=memory    -> data in RAM (Practice 2, SIS 1: simple start)
STORAGE=postgres  -> Amazon RDS PostgreSQL, password read from Secrets Manager (Practice 4)
STORAGE=dynamodb  -> Amazon DynamoDB table with GSI "ByUser" (SIS 2, SIS 3)
"""
import json
import os
import threading
from datetime import datetime, timezone


class Conflict(Exception):
    """The room is already booked for this slot."""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MemoryStorage:
    name = "memory"

    def __init__(self):
        self._items = {}
        self._lock = threading.Lock()

    def create(self, booking):
        key = (booking["roomId"], booking["slot"])
        with self._lock:
            if key in self._items:
                raise Conflict()
            self._items[key] = dict(booking)
        return booking

    def list_by_room(self, room_id, date):
        return sorted(
            (b for (r, s), b in self._items.items() if r == room_id and s.startswith(date)),
            key=lambda b: b["slot"],
        )

    def list_by_user(self, user_id):
        return sorted((b for b in self._items.values() if b["userId"] == user_id), key=lambda b: b["slot"])


class DynamoStorage:
    """Table: PK roomId, SK slot. GSI ByUser: PK userId, SK slot.

    Access patterns (all served by Query, never Scan):
      1. bookings of one room on one day -> Query PK=roomId, SK begins_with date
      2. bookings of one user            -> Query GSI ByUser PK=userId
      3. one booking                     -> GetItem roomId + slot
    """

    name = "dynamodb"

    def __init__(self, table_name):
        import boto3

        self.table = boto3.resource("dynamodb").Table(table_name)

    def create(self, booking):
        from botocore.exceptions import ClientError

        try:
            self.table.put_item(Item=booking, ConditionExpression="attribute_not_exists(slot)")
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict() from err
            raise
        return booking

    def _query_all(self, **kwargs):
        items = []
        while True:
            page = self.table.query(**kwargs)
            items.extend(page["Items"])
            if "LastEvaluatedKey" not in page:  # pagination: never trust a single page
                return items
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def list_by_room(self, room_id, date):
        from boto3.dynamodb.conditions import Key

        return self._query_all(KeyConditionExpression=Key("roomId").eq(room_id) & Key("slot").begins_with(date))

    def list_by_user(self, user_id):
        from boto3.dynamodb.conditions import Key

        return self._query_all(IndexName="ByUser", KeyConditionExpression=Key("userId").eq(user_id))


class PostgresStorage:
    """RDS PostgreSQL. Endpoint from DB_HOST, credentials from the secret in DB_SECRET_ARN.

    No password in code or in environment variables: the instance role reads the secret.
    """

    name = "postgres"

    def __init__(self, host, secret_arn, dbname="postgres"):
        import boto3

        secret = json.loads(boto3.client("secretsmanager").get_secret_value(SecretId=secret_arn)["SecretString"])
        self.conninfo = dict(host=host, dbname=dbname, user=secret["username"],
                             password=secret["password"], sslmode="require", connect_timeout=5)
        with self._conn() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS bookings (
                       room_id TEXT NOT NULL, slot TEXT NOT NULL, user_id TEXT NOT NULL,
                       created_at TEXT NOT NULL, status TEXT NOT NULL,
                       PRIMARY KEY (room_id, slot))"""
            )
            conn.execute("CREATE INDEX IF NOT EXISTS bookings_user ON bookings (user_id, slot)")

    def _conn(self):
        import psycopg

        # A new connection per request keeps the code simple and survives a Multi-AZ failover
        # (the endpoint DNS name moves to the standby; we never cache an IP).
        return psycopg.connect(**self.conninfo)

    @staticmethod
    def _row(r):
        return {"roomId": r[0], "slot": r[1], "userId": r[2], "createdAt": r[3], "status": r[4]}

    def create(self, booking):
        import psycopg

        try:
            with self._conn() as conn:
                conn.execute(
                    "INSERT INTO bookings VALUES (%s, %s, %s, %s, %s)",
                    (booking["roomId"], booking["slot"], booking["userId"], booking["createdAt"], booking["status"]),
                )
        except psycopg.errors.UniqueViolation as err:
            raise Conflict() from err
        return booking

    def list_by_room(self, room_id, date):
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT room_id, slot, user_id, created_at, status FROM bookings "
                "WHERE room_id = %s AND slot LIKE %s ORDER BY slot", (room_id, date + "%")).fetchall()
        return [self._row(r) for r in rows]

    def list_by_user(self, user_id):
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT room_id, slot, user_id, created_at, status FROM bookings "
                "WHERE user_id = %s ORDER BY slot", (user_id,)).fetchall()
        return [self._row(r) for r in rows]


def from_env():
    kind = os.environ.get("STORAGE", "memory")
    if kind == "dynamodb":
        return DynamoStorage(os.environ["TABLE_NAME"])
    if kind == "postgres":
        return PostgresStorage(os.environ["DB_HOST"], os.environ["DB_SECRET_ARN"], os.environ.get("DB_NAME", "postgres"))
    return MemoryStorage()
