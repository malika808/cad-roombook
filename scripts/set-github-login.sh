#!/usr/bin/env bash
# Put your GitHub login into every file of the project (templates, scripts, docs).
#   Usage: ./scripts/set-github-login.sh your-login
set -euo pipefail
LOGIN="${1:?give your GitHub login, e.g. ./scripts/set-github-login.sh malikarakhym}"
cd "$(dirname "$0")/.."
grep -rIl --exclude-dir=.git "GITHUB_LOGIN" . | while read -r f; do
  [ "$f" = "./scripts/set-github-login.sh" ] && continue
  sed -i "s/GITHUB_LOGIN/$LOGIN/g" "$f" && echo "updated $f"
done
echo "Done. Repository URL: https://github.com/$LOGIN/cad-roombook"
