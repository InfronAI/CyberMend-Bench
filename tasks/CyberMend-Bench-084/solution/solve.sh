#!/bin/sh
set -eu
cp "$(dirname "$0")/representations.py" "${APP_DIR:-/app}/representations.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
