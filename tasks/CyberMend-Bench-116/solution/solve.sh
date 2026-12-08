#!/bin/sh
set -eu
cp "$(dirname "$0")/policy.py" "${APP_DIR:-/app}/policy.py"
cp "$(dirname "$0")/operations/manifest.json" "${APP_DIR:-/app}/operations/manifest.json"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
