#!/bin/sh
# exp005 retries: facility-exception tasks per model, sequential.
cd /Users/apple/Projects/CyberMend-Bench || exit 1
for slug in glm-5.3-flash qwen3.7-flash mimo-v2.6-flash gemini-2.5-flash-lite; do
  echo "=== exp005-retry $slug start $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
  python3 -m benchkit.runs "exp005-retry-$slug" "evaluation/configs/exp005-models/$slug-retry.json" > "evaluation/reports/exp005-cheap-models/retry-$slug.log" 2>&1
  echo "=== exp005-retry $slug exit=$? end $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
done
echo "=== exp005 RETRIES DONE $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log