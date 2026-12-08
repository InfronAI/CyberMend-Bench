#!/bin/sh
set -eu
cp "$(dirname "$0")/browser_context.py" "${APP_DIR:-/app}/browser_context.py"
cp "$(dirname "$0")/security/server.py" "${APP_DIR:-/app}/server.py"
