#!/usr/bin/env python3
"""Attach to the already-running exp009 harbor batch (queue driver was killed).

Waits for the live harbor process to exit, then records state and summarizes.
Does NOT start a new batch.
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path('/Users/apple/Projects/CyberMend-Bench')
RPT = ROOT / 'evaluation/reports/exp009-ergo-1.0'
STATE = RPT / 'state.json'
LOG = RPT / 'queue.log'
JOB = ROOT / 'evaluation/jobs/exp009/claude-code/infron%2Famazon%2Fergo-1.0/2026-12-07T14-03-45Z__ba9d19a82c83'
PIDS = [42316, 42317]  # benchkit/runs.py, harbor run


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    with open(LOG, 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def main():
    os.chdir(ROOT)
    log(f'attach: waiting for harbor pids {PIDS}')
    while any(alive(p) for p in PIDS):
        time.sleep(60)
    log('attach: harbor processes exited')
    # count valid-reward trials in the batch
    n_trials = n_valid = 0
    for rd in JOB.glob('*/result.json'):
        n_trials += 1
        try:
            d = json.loads(rd.read_text())
            if d.get('reward_valid'):
                n_valid += 1
        except (OSError, ValueError):
            pass
    log(f'attach: {n_trials} trial results, {n_valid} valid rewards (expect 117)')
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    state['amazon-ergo-1.0'] = {'status': 'done' if n_trials >= 117 else 'incomplete',
                                'trials': n_trials, 'valid': n_valid,
                                'note': 'queue driver killed by harness timeout; batch continued detached'}
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    log('summarize start')
    with open(RPT / 'summary.txt', 'w') as sf:
        rc = subprocess.call(['python3', '-I', 'evaluation/configs/summarize.py',
                              str(JOB), '--report-dir', str(RPT)],
                             stdout=sf, stderr=subprocess.STDOUT)
    log(f'summarize exit={rc}')
    log('exp009 ALL DONE')


if __name__ == '__main__':
    main()