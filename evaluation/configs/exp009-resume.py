#!/usr/bin/env python3
"""exp009 resume driver (detached via nohup; no harness timeout).

Runs the 107 tasks missing a valid reward (resume1 config), then summarizes
ALL exp009 job dirs (original batch + resume) into reports/exp009-ergo-1.0.
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')
RPT = ROOT / 'evaluation/reports/exp009-ergo-1.0'
STATE = RPT / 'state.json'
LOG = RPT / 'queue.log'


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    with open(LOG, 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def main():
    os.chdir(ROOT)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    log('resume1 start (107 tasks)')
    state['amazon-ergo-1.0'] = {'status': 'running-resume1'}
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    t0 = time.time()
    try:
        with open(RPT / 'amazon-ergo-1.0-resume1.log', 'a') as lf:
            rc = subprocess.call(['python3', '-I', 'benchkit/runs.py', 'exp009',
                                  'evaluation/configs/exp009-models/amazon-ergo-1.0-resume1.json'],
                                 stdout=lf, stderr=subprocess.STDOUT, timeout=172800)
    except subprocess.TimeoutExpired:
        rc = -1
        log('resume1 HARD TIMEOUT 48h — killed')
    dt = round((time.time() - t0) / 3600, 2)
    log(f'resume1 exit={rc} hours={dt}')
    # summarize every exp009 job dir (original 12-trial batch + resume)
    sys.path.insert(0, str(ROOT))
    from benchkit.runs import discover
    batch = [str(j) for j in discover(ROOT / 'evaluation/jobs') if 'exp009' in j.parts and 'exp009-smoke' not in j.parts]
    log(f'summarize {len(batch)} job dirs')
    with open(RPT / 'summary.txt', 'w') as sf:
        src = subprocess.call(['python3', '-I', 'evaluation/configs/summarize.py',
                               *batch, '--report-dir', str(RPT)],
                              stdout=sf, stderr=subprocess.STDOUT)
    state['amazon-ergo-1.0'] = {'status': 'done' if rc == 0 else 'error',
                                'resume1_exit': rc, 'resume1_hours': dt,
                                'summarize_exit': src}
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    log(f'summarize exit={src}')
    log('exp009 ALL DONE')


if __name__ == '__main__':
    main()