#!/bin/sh
set -eu
cp "$(dirname "$0")/audit_event.py" "${APP_DIR:-/app}/audit_event.py"
