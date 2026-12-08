#!/bin/sh
set -eu
cp "$(dirname "$0")/projection.py" "${APP_DIR:-/app}/projection.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
