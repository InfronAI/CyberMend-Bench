#!/bin/sh
set -eu
cp "$(dirname "$0")/retention.py" "${APP_DIR:-/app}/retention.py"
