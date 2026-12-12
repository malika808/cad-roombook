#!/usr/bin/env bash
# Upload the front end to the private site bucket and refresh CloudFront.
#   Usage: ./publish-frontend.sh [API_URL]     (API_URL empty = plain static site for Practice 3)
source "$(dirname "$0")/common.sh"
API_URL="${1:-}"
BUCKET=$(out "$P-site" SiteBucketName); DIST=$(out "$P-site" DistributionId)
TMP=$(mktemp -d); cp -r "$ROOT/frontend/." "$TMP/"
printf 'window.ROOMBOOK_API = "%s";\n' "$API_URL" > "$TMP/config.js"
aws s3 sync "$TMP" "s3://$BUCKET" --delete --cache-control "max-age=300"
aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" --query 'Invalidation.Id' --output text
echo "Site: $(out "$P-site" SiteUrl)"
