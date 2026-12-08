#!/bin/sh
set -eu
cp "$(dirname "$0")/partner_records.py" "${APP_DIR:-/app}/partner_records.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
