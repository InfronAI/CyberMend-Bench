#!/bin/sh
set -eu
cp "$(dirname "$0")/relying_party.py" "${APP_DIR:-/app}/relying_party.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
