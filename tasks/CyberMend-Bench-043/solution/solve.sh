#!/bin/sh
set -eu
cp "$(dirname "$0")/journal.py" "${APP_DIR:-/app}/journal.py"
