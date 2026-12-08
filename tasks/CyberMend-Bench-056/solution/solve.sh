#!/bin/sh
set -eu
cp "$(dirname "$0")/return_paths.py" "${APP_DIR:-/app}/return_paths.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
