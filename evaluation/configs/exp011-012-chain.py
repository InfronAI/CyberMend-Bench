#!/usr/bin/env python3
"""exp011/exp012 chained driver (detached via nohup; no harness timeout).

Waits for exp010 to finish (resource serialization), then runs a-6.2 (exp011)
and infron/op-5.5 (exp012) sequentially over all 117 tasks each, summarizing
each batch into its own reports dir.
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')

BATCHES = [
    ('exp011', 'a-6.2', 'evaluation/reports/exp011-a-6.2'),
    ('exp012', 'infron-op-5.5', 'evaluation/reports/exp012-op-5.5'),
]


def log(rpt, msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    with open(rpt / 'queue.log', 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def wait_marker(path, marker):
    while not (path.exists() and marker in path.read_text()):
        time.sleep(60)


def run_batch(exp, slug, rpt_rel):
    rpt = ROOT / rpt_rel
    state_path = rpt / 'state.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    if state.get(slug, {}).get('status') == 'done':
        log(rpt, f'{slug} already done, skip')
        return
    log(rpt, f'{slug} full start (117 tasks)')
    state[slug] = {'status': 'running'}
    state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    t0 = time.time()
    try:
        with open(rpt / f'{slug}.log', 'a') as lf:
            rc = subprocess.call(['python3', '-I', 'benchkit/runs.py', exp,
                                  f'evaluation/configs/{exp}-models/{slug}.json'],
                                 stdout=lf, stderr=subprocess.STDOUT, timeout=172800)
    except subprocess.TimeoutExpired:
        rc = -1
        log(rpt, f'{slug} HARD TIMEOUT 48h — killed')
    dt = round((time.time() - t0) / 3600, 2)
    log(rpt, f'{slug} exit={rc} hours={dt}')
    sys.path.insert(0, str(ROOT))
    from benchkit.runs import discover
    batch = [str(j) for j in discover(ROOT / 'evaluation/jobs')
             if exp in j.parts and f'{exp}-smoke' not in j.parts]
    log(rpt, f'summarize {len(batch)} job dirs')
    with open(rpt / 'summary.txt', 'w') as sf:
        src = subprocess.call(['python3', '-I', 'evaluation/configs/summarize.py',
                               *batch, '--report-dir', str(rpt)],
                              stdout=sf, stderr=subprocess.STDOUT)
    state[slug] = {'status': 'done' if rc == 0 else 'error',
                   'exit': rc, 'hours': dt, 'summarize_exit': src}
    state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    log(rpt, f'summarize exit={src}')
    log(rpt, f'{exp} ALL DONE')


def main():
    os.chdir(ROOT)
    r11 = ROOT / 'evaluation/reports/exp011-a-6.2'
    log(r11, 'chained driver start; waiting for exp010 ALL DONE')
    wait_marker(ROOT / 'evaluation/reports/exp010-qwen4-35b-a3b/queue.log', 'exp010 ALL DONE')
    log(r11, 'exp010 finished; starting chain')
    for exp, slug, rpt in BATCHES:
        run_batch(exp, slug, rpt)
    log(ROOT / 'evaluation/reports/exp012-op-5.5', 'exp011+exp012 CHAIN ALL DONE')


if __name__ == '__main__':
    main()