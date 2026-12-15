#!/usr/bin/env bash
# Upload the generated dataset to the landing container (day 21).
# Usage: setup/upload_data.sh <storage-account-name>
set -euo pipefail
ACCOUNT="${1:?storage account name}"
SRC="$(dirname "$0")/../data/cartwise_data"
[ -d "$SRC" ] || { echo "Run python data/generate_data.py --out data/cartwise_data first"; exit 1; }
az storage fs directory upload --account-name "$ACCOUNT" -f landing \
  -s "$SRC/*" --recursive --auth-mode login
echo "Uploaded $(find "$SRC" -type f | wc -l) files to $ACCOUNT/landing"
