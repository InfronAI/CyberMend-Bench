#!/bin/sh
set -eu
cp "$(dirname "$0")/policy.py" "${APP_DIR:-/app}/policy.py"
cp "$(dirname "$0")/browsers.json" "${APP_DIR:-/app}/browsers.json"
cp "$(dirname "$0")/security/rooms.py" "${APP_DIR:-/app}/rooms.py"
