"""Practice 3: a presigned URL for a private object - works first, then expires.

Run in CloudShell (your own user credentials, so the URL really lives for EXPIRES seconds;
URLs signed with temporary role credentials die when the session dies).
    python3 p3-presigned.py <FilesBucketName> [seconds]
"""
import sys
import time
import urllib.error
import urllib.request

import boto3

bucket = sys.argv[1]
expires = int(sys.argv[2]) if len(sys.argv) > 2 else 60
key = "private/room-rules.txt"
s3 = boto3.client("s3", config=boto3.session.Config(signature_version="s3v4"))
s3.put_object(Bucket=bucket, Key=key, ContentType="text/plain",
              Body=b"RoomBook rules: max 2 hours per day, leave the room clean, no food.\n")


def get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.read().decode()[:60]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:120]


plain = f"https://{bucket}.s3.amazonaws.com/{key}"
print("1. Plain URL, no signature   ->", get(plain))
url = s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=expires)
print(f"2. Presigned URL ({expires} s):\n   {url[:110]}...")
print("   now                       ->", get(url))
print(f"3. Waiting {expires + 5} s for it to expire...")
time.sleep(expires + 5)
print("   after expiry              ->", get(url))
