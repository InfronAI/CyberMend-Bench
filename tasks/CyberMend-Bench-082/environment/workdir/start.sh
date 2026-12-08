#!/bin/sh
set -eu
cd /app
python -BI /opt/benchkit/runtime_info.py > /tmp/harbor-runtime.json
mkdir -p /tmp/harbor-patch-base
cp -a /app/. /tmp/harbor-patch-base/
exec python -B -m server --port 8080
