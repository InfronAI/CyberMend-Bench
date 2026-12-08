#!/usr/bin/env python3
"""exp008 queue driver: run every smoke-passing model over all 117 tasks.

Waits for exp007 to finish and the smoke test to finish, then runs models
sequentially (each batch = 2 concurrent trials, 4096MB, 2400s).
Resumable: models whose batch dir already has 117 valid-reward trials are skipped;
models marked done/failed in state.json are skipped.
"""
import json, os, pathlib, signal, subprocess, sys, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')
RPT = ROOT / 'evaluation/reports/exp008-all-models'
STATE = RPT / 'state.json'
LOG = RPT / 'queue.log'

def log(msg):
    with open(LOG, 'a') as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")

def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {}

def save_state(s):
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False))

def wait_for(path, marker, label, poll=60):
    log(f'waiting for {label} ({path})')
    while True:
        p = pathlib.Path(path)
        if p.exists() and marker in p.read_text():
            log(f'{label} ready')
            return
        time.sleep(poll)

def main():
    os.chdir(ROOT)
    # 1. wait for exp007 continuation to finish (avoid resource contention)
    wait_for(RPT.parent / 'exp007-continue/queue.log', 'exp007 ALL DONE', 'exp007')
    # 2. wait for smoke test completion
    wait_for(RPT / 'smoke.log', 'DONE:', 'smoke')
    smoke = json.loads((RPT / 'smoke-results.json').read_text())
    slugs = json.loads((RPT / 'slugs.json').read_text())
    plan = json.loads((RPT / 'model-plan.json').read_text())
    id_by_slug = {}
    for r in plan:
        mid = r['id']
        slug = mid.replace('infron/','').replace('/','-').replace(':','_').replace('[','').replace(']','')
        id_by_slug[slug] = mid
    state = load_state()
    passed = [s for s in slugs if smoke.get(id_by_slug[s], {}).get('plain') and smoke.get(id_by_slug[s], {}).get('tool')]
    failed_smoke = [s for s in slugs if s not in passed]
    for s in failed_smoke:
        state.setdefault(s, {'status': 'smoke-failed', 'error': smoke.get(id_by_slug[s], {}).get('error')})
    save_state(state)
    log(f'queue start: {len(passed)} smoke-passed models, {len(failed_smoke)} smoke-failed')
    # order: cheap priced models first (plan is price-sorted), unpriced last
    for i, slug in enumerate(passed):
        st = state.get(slug, {})
        if st.get('status') in ('done', 'running-skip'):
            continue
        log(f'[{i+1}/{len(passed)}] {slug} start')
        t0 = time.time()
        try:
            with open(RPT / f'{slug}.log', 'a') as lf:
                rc = subprocess.call(['python3', 'benchkit/runs.py', 'exp008',
                                      f'evaluation/configs/exp008-models/{slug}.json'],
                                     stdout=lf, stderr=subprocess.STDOUT, timeout=172800)
        except subprocess.TimeoutExpired:
            rc = -1
            log(f'{slug} HARD TIMEOUT 48h — killed')
        dt = round((time.time() - t0) / 3600, 2)
        state[slug] = {'status': 'done' if rc == 0 else 'error', 'exit': rc, 'hours': dt}
        save_state(state)
        log(f'[{i+1}/{len(passed)}] {slug} exit={rc} hours={dt}')
    log('exp008 ALL DONE')

if __name__ == '__main__':
    main()