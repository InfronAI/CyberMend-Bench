#!/bin/sh
set -eu
cp "$(dirname "$0")/key_registry.py" "${APP_DIR:-/app}/key_registry.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
