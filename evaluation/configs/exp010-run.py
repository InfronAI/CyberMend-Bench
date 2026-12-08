#!/usr/bin/env python3
"""exp010 full-run driver (detached via nohup; no harness timeout).

Runs infron/qwen/qwen4-35b-a3b over all 117 tasks (2 concurrent trials),
then summarizes the batch into reports/exp010-qwen4-35b-a3b.
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')
RPT = ROOT / 'evaluation/reports/exp010-qwen4-35b-a3b'
STATE = RPT / 'state.json'
LOG = RPT / 'queue.log'
SLUG = 'qwen-qwen4-35b-a3b'


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    with open(LOG, 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def main():
    os.chdir(ROOT)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    log(f'{SLUG} full start (117 tasks)')
    state[SLUG] = {'status': 'running'}
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    t0 = time.time()
    try:
        with open(RPT / f'{SLUG}.log', 'a') as lf:
            rc = subprocess.call(['python3', '-I', 'benchkit/runs.py', 'exp010',
                                  f'evaluation/configs/exp010-models/{SLUG}.json'],
                                 stdout=lf, stderr=subprocess.STDOUT, timeout=172800)
    except subprocess.TimeoutExpired:
        rc = -1
        log(f'{SLUG} HARD TIMEOUT 48h — killed')
    dt = round((time.time() - t0) / 3600, 2)
    log(f'{SLUG} exit={rc} hours={dt}')
    sys.path.insert(0, str(ROOT))
    from benchkit.runs import discover
    batch = [str(j) for j in discover(ROOT / 'evaluation/jobs')
             if 'exp010' in j.parts and 'exp010-smoke' not in j.parts]
    log(f'summarize {len(batch)} job dirs')
    with open(RPT / 'summary.txt', 'w') as sf:
        src = subprocess.call(['python3', '-I', 'evaluation/configs/summarize.py',
                               *batch, '--report-dir', str(RPT)],
                              stdout=sf, stderr=subprocess.STDOUT)
    state[SLUG] = {'status': 'done' if rc == 0 else 'error',
                   'exit': rc, 'hours': dt, 'summarize_exit': src}
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    log(f'summarize exit={src}')
    log('exp010 ALL DONE')


if __name__ == '__main__':
    main()