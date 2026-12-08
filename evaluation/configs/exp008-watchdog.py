#!/usr/bin/env python3
"""Keep the exp008 adapter alive: restart it if the listener dies."""
import os, subprocess, time, urllib.request
ROOT='/Users/apple/Projects/CyberMend-Bench'
LOG=ROOT+'/evaluation/reports/exp008-all-models/watchdog.log'
def log(m):
    with open(LOG,'a') as f: f.write(time.strftime('%FT%TZ',time.gmtime())+' '+m+'\n')
def alive():
    try:
        urllib.request.urlopen('http://localhost:3426/v1/models', timeout=10).read()
        return True
    except Exception:
        return False
while True:
    if not alive():
        log('adapter down — restarting')
        subprocess.Popen(['python3', ROOT+'/evaluation/configs/exp008-adapter.py'],
                         stdout=open(ROOT+'/evaluation/reports/exp008-all-models/adapter-stdout.log','a'),
                         stderr=subprocess.STDOUT, cwd=ROOT)
        time.sleep(10)
    time.sleep(60)
