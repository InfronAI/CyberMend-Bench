#!/bin/sh
set -eu
cp "$(dirname "$0")/lookup.py" "${APP_DIR:-/app}/lookup.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
