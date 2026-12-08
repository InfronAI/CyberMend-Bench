#!/bin/sh
# exp006: regrade trials whose verdict was hurt by verifier execution errors.
cd /Users/apple/Projects/CyberMend-Bench || exit 1
mkdir -p evaluation/reports/exp006-regrade
python3 -B - <<'PYEOF' > evaluation/reports/exp006-regrade/plan.txt
import json, pathlib
targets = json.loads(pathlib.Path('evaluation/reports/exp006-regrade-targets.json').read_text())
for t in targets:
    p = pathlib.Path(t)
    task = p.name.split('__')[0]
    if 'qwen4-max' in t and task.endswith('050'):
        continue  # already regraded
    model = p.parent.parent.name.replace('%2F','-')
    print(f'{t}\t{task}\t{model}')
PYEOF
while IFS="$(printf '\t')" read -r trial task model; do
  echo "=== exp006 $model $task start $(date -u +%FT%TZ) ===" >> evaluation/reports/exp006-regrade/queue.log
  .venv-harbor/bin/python .venv-harbor/bin/harbor trial regrade "$trial" -p "tasks/$task" -o "evaluation/jobs/exp006-regrade/$model-$task" >> "evaluation/reports/exp006-regrade/$model-$task.log" 2>&1
  echo "=== exp006 $model $task exit=$? end $(date -u +%FT%TZ) ===" >> evaluation/reports/exp006-regrade/queue.log
done < evaluation/reports/exp006-regrade/plan.txt
echo "=== exp006 ALL DONE $(date -u +%FT%TZ) ===" >> evaluation/reports/exp006-regrade/queue.log
