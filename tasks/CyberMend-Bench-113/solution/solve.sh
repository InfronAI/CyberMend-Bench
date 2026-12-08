#!/bin/sh
set -eu
cp "$(dirname "$0")/versions.py" "${APP_DIR:-/app}/versions.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
