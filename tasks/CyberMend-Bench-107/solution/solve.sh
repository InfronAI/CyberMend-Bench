#!/bin/sh
set -eu
cp "$(dirname "$0")/grants.py" "${APP_DIR:-/app}/grants.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
