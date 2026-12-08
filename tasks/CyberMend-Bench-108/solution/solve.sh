#!/bin/sh
set -eu
cp "$(dirname "$0")/provenance.py" "${APP_DIR:-/app}/provenance.py"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
