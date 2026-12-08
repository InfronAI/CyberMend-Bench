#!/bin/sh
set -eu
cp "$(dirname "$0")/recovery.py" "${APP_DIR:-/app}/recovery.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
