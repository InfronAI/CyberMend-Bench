#!/bin/sh
set -eu
cp "$(dirname "$0")/uploads.py" "${APP_DIR:-/app}/uploads.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
