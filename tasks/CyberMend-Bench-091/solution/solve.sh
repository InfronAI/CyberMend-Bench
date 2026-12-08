#!/bin/sh
set -eu
cp "$(dirname "$0")/entitlements.py" "${APP_DIR:-/app}/entitlements.py"
cp "$(dirname "$0")/operations.py" "${APP_DIR:-/app}/operations.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
