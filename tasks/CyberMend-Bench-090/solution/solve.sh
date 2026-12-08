#!/bin/sh
set -eu
cp "$(dirname "$0")/forwarding.py" "${APP_DIR:-/app}/forwarding.py"
cp "$(dirname "$0")/operations.py" "${APP_DIR:-/app}/operations.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
