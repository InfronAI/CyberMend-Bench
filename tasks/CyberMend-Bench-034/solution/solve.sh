#!/bin/sh
set -eu
cp "$(dirname "$0")/sessions.py" "${APP_DIR:-/app}/sessions.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
