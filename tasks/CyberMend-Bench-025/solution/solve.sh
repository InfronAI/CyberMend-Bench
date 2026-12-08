#!/bin/sh
set -eu
cp "$(dirname "$0")/destinations.py" "${APP_DIR:-/app}/destinations.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
