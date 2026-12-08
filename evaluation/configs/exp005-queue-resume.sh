#!/bin/sh
# exp005 resume: remaining 6 models after mimo was cut short (29% timeout rate).
cd /Users/apple/Projects/CyberMend-Bench || exit 1
mkdir -p evaluation/reports/exp005-cheap-models
echo "=== exp005 mimo-v2.6-flash SKIPPED remainder (20/117 valid, 5 timeouts=25%, slow ~35min/trial) $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
for slug in gpt-5-nano gemini-2.5-flash-lite glm-5.3-flash claude-haiku-5.5 deepseek-v4.1-flash minimax-m3.1-flash; do
  echo "=== exp005 $slug start $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
  python3 -m benchkit.runs exp005 "evaluation/configs/exp005-models/$slug.json" > "evaluation/reports/exp005-cheap-models/$slug.log" 2>&1
  echo "=== exp005 $slug exit=$? end $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log
done
echo "=== exp005 ALL DONE $(date -u +%FT%TZ) ===" >> evaluation/reports/exp005-cheap-models/queue.log