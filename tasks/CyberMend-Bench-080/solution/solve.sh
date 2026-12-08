#!/bin/sh
set -eu
cp "$(dirname "$0")/messages.py" "${APP_DIR:-/app}/messages.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
