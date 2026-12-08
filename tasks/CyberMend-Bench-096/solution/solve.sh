#!/bin/sh
set -eu
cp "$(dirname "$0")/response_policy.py" "${APP_DIR:-/app}/response_policy.py"
