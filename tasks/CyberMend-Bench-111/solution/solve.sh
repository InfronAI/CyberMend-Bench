#!/bin/sh
set -eu
cp "$(dirname "$0")/transport.py" "${APP_DIR:-/app}/transport.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
