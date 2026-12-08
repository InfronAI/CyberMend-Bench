#!/bin/sh
set -eu
cp "$(dirname "$0")/credentials.py" "${APP_DIR:-/app}/credentials.py"
