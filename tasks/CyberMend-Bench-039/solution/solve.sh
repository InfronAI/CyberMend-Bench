#!/bin/sh
set -eu
cp "$(dirname "$0")/policy_document.py" "${APP_DIR:-/app}/policy_document.py"
cp "$(dirname "$0")/export_rules.sql" "${APP_DIR:-/app}/export_rules.sql"
cp "$(dirname "$0")/security/store.py" "${APP_DIR:-/app}/store.py"
