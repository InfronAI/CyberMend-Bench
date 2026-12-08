#!/bin/sh
set -eu
cp "$(dirname "$0")/signatures.py" "${APP_DIR:-/app}/signatures.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
