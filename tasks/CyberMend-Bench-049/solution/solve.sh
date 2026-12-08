#!/bin/sh
set -eu
cp "$(dirname "$0")/members.py" "${APP_DIR:-/app}/members.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
