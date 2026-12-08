#!/bin/sh
set -eu
cp "$(dirname "$0")/session_state.py" "${APP_DIR:-/app}/session_state.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
