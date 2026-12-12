#!/usr/bin/env bash
# Practice 3: private bucket + CloudFront (OAC, HTTPS only) + versioning/lifecycle.
source "$(dirname "$0")/common.sh"
deploy "$P-site" "$INFRA/static-site.yaml"
"$(dirname "$0")/publish-frontend.sh" ""
URL=$(out "$P-site" SiteUrl); BUCKET=$(out "$P-site" SiteBucketName)
echo; echo "== 1. HTTP is redirected to HTTPS"
curl -sI "${URL/https/http}/" | grep -iE '^(HTTP|location)'
echo "== 2. Through CloudFront: 200. Twice, so the second answer is a cache hit"
curl -sI "$URL/style.css" | grep -iE '^(HTTP|x-cache)'; sleep 2
curl -sI "$URL/style.css" | grep -iE '^(HTTP|x-cache|age)'
echo "== 3. Directly from S3: 403 (the bucket is private)"
curl -sI "https://$BUCKET.s3.$AWS_REGION.amazonaws.com/index.html" | head -1
echo "== 4. Block Public Access, versioning, lifecycle"
aws s3api get-public-access-block --bucket "$BUCKET" --output table
aws s3api get-bucket-versioning --bucket "$BUCKET"
aws s3api get-bucket-lifecycle-configuration --bucket "$BUCKET" > "$ROOT/evidence-p3-lifecycle.json" && cat "$ROOT/evidence-p3-lifecycle.json"
