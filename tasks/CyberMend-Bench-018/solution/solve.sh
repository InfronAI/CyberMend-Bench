#!/bin/sh
set -eu
cp "$(dirname "$0")/jobspec.py" "${APP_DIR:-/app}/jobspec.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
