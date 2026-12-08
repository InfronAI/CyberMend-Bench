#!/bin/sh
# exp005: run all 8 cheap-model full batches sequentially.
cd /Users/apple/Projects/CyberMend-Bench || exit 1
mkdir -p evaluation/reports/exp005-cheap-models
for slug in qwen3.7-flash mimo-v2.6-flash gpt-5-nano gemini-2.5-flash-lite glm-5.3-flash claude-haiku-5.5 deepseek-v4.1-flash minimax-m3.1-flash; do
  echo "=== exp005 $slug start $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
  python3 -m benchkit.runs exp005 "evaluation/configs/exp005-models/$slug.json" > "evaluation/reports/exp005-cheap-models/$slug.log" 2>&1
  echo "=== exp005 $slug exit=$? end $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
done
echo "=== exp005 ALL DONE $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log