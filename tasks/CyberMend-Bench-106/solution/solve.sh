#!/bin/sh
set -eu
cp "$(dirname "$0")/meter.py" "${APP_DIR:-/app}/meter.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
