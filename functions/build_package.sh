#!/usr/bin/env bash
# Copies the week 1 validator into the function app and zips it for deployment (days 29 and 39).
set -euo pipefail
cd "$(dirname "$0")"
rm -rf vendor && mkdir -p vendor
cp -r ../python/cartwise_validator vendor/cartwise_validator
rm -rf vendor/cartwise_validator/tests
zip -qr func.zip function_app.py routing.py host.json requirements.txt vendor
echo "Built functions/func.zip"
