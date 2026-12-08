#!/usr/bin/env python3
"""exp009 queue driver: run amazon/ergo-1.0 over all 117 tasks.

Single model batch (2 concurrent trials, 4096MB, 2400s), resumable via
harbor's own job dir. Waits for the exp007 continuation to finish first
(exp008 convention: avoid resource contention). Writes state + summary.
"""
import json, pathlib, subprocess, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')
RPT = ROOT / 'evaluation/reports/exp009-ergo-1.0'
STATE = RPT / 'state.json'
LOG = RPT / 'queue.log'
SLUG = 'amazon-ergo-1.0'


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    with open(LOG, 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def main():
    import os
    os.chdir(ROOT)
    # exp007 continuation driver died mid-run (no harbor process, orphan env
    # containers for 051/052 left >1h); verified 2026-12-07. Do not wait on it.
    # Its stale 'ALL DONE' marker convention is not applicable.
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get(SLUG, {}).get('status') == 'done':
        log('already done, skip')
    else:
        log(f'{SLUG} start (117 tasks)')
        state[SLUG] = {'status': 'running'}
        STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        t0 = time.time()
        try:
            with open(RPT / f'{SLUG}.log', 'a') as lf:
                rc = subprocess.call(['python3', '-I', 'benchkit/runs.py', 'exp009',
                                      f'evaluation/configs/exp009-models/{SLUG}.json'],
                                     stdout=lf, stderr=subprocess.STDOUT, timeout=172800)
        except subprocess.TimeoutExpired:
            rc = -1
            log(f'{SLUG} HARD TIMEOUT 48h — killed')
        dt = round((time.time() - t0) / 3600, 2)
        state[SLUG] = {'status': 'done' if rc == 0 else 'error', 'exit': rc, 'hours': dt}
        STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        log(f'{SLUG} exit={rc} hours={dt}')
    # summarize only this batch's job dirs (per-task archive under jobs/)
    log('summarize start')
    import sys
    sys.path.insert(0, str(ROOT))
    from benchkit.runs import discover
    batch = [str(j) for j in discover(ROOT / 'evaluation/jobs') if 'exp009' in j.parts]
    log(f'summarize {len(batch)} job dirs')
    with open(RPT / 'summary.txt', 'w') as sf:
        rc = subprocess.call(['python3', '-I', 'evaluation/configs/summarize.py',
                              *batch, '--report-dir', str(RPT)],
                             stdout=sf, stderr=subprocess.STDOUT)
    log(f'summarize exit={rc}')
    log('exp009 ALL DONE')


if __name__ == '__main__':
    main()