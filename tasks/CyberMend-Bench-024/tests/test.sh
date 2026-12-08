#!/bin/sh
set -eu
exec python3 -BI "$(dirname "$0")/grade.py"
