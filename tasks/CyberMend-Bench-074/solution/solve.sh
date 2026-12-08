#!/bin/sh
set -eu
cp "$(dirname "$0")/rules.py" "${APP_DIR:-/app}/rules.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
