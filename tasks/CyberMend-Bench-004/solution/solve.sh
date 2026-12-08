#!/bin/sh
set -eu
cp "$(dirname "$0")/library.py" "${APP_DIR:-/app}/library.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
