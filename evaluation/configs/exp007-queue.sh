#!/bin/sh
# exp007: finish the 3 cut models (mimo 100 remaining, gemini 41, minimax 107).
cd /Users/apple/Projects/CyberMend-Bench || exit 1
mkdir -p evaluation/reports/exp007-continue
for slug in gemini-2.5-flash-lite mimo-v2.6-flash minimax-m3.1-flash; do
  echo "=== exp007 $slug start $(date -u +%FT%TZ) ===" >> evaluation/reports/exp007-continue/queue.log
  python3 -m benchkit.runs exp007 "evaluation/configs/exp007-continue/$slug.json" > "evaluation/reports/exp007-continue/$slug.log" 2>&1
  echo "=== exp007 $slug exit=$? end $(date -u +%FT%TZ) ===" >> evaluation/reports/exp007-continue/queue.log
done
echo "=== exp007 ALL DONE $(date -u +%FT%TZ) ===" >> evaluation/reports/exp007-continue/queue.log