#!/usr/bin/env python3
"""Smoke-test infron models via the Anthropic proxy: plain reply + tool call.

Usage: python3 evaluation/configs/exp008-smoke.py <ids-file-or-plan-json> <out-json> [workers]
Reads model ids (one per line, or exp008 model-plan.json), writes results dict.
"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = "http://localhost:3425"
KEY = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")

def post(payload, timeout):
    req = urllib.request.Request(
        BASE + "/v1/messages",
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json",
                 "x-api-key": KEY,
                 "authorization": "Bearer " + KEY,
                 "user-agent": "claude-cli/2.0.0 (external, cli)",
                 "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def smoke(mid):
    t0 = time.time()
    res = {"id": mid, "plain": False, "tool": False, "error": None, "sec": 0}
    try:
        d = post({"model": mid, "max_tokens": 512,
                  "messages": [{"role": "user", "content": "Reply with exactly: OK"}]}, 120)
        text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
        res["plain"] = "OK" in text.upper()
        if not res["plain"]:
            res["error"] = "plain-no-OK: " + text[:120]
    except Exception as e:
        res["error"] = f"plain: {type(e).__name__}: {str(e)[:200]}"
        res["sec"] = round(time.time() - t0, 1)
        return res
    try:
        d = post({"model": mid, "max_tokens": 1024,
                  "tools": [{"name": "get_weather",
                             "description": "Get weather for a city",
                             "input_schema": {"type": "object",
                                              "properties": {"city": {"type": "string"}},
                                              "required": ["city"]}}],
                  "messages": [{"role": "user",
                                "content": "Use the get_weather tool to check the weather in Paris. You must call the tool."}]}, 180)
        res["tool"] = any(b.get("type") == "tool_use" and b.get("name") == "get_weather"
                          for b in d.get("content", []))
        if not res["tool"] and not res["error"]:
            res["error"] = "no-tool-call stop=" + str(d.get("stop_reason"))
    except Exception as e:
        res["error"] = f"tool: {type(e).__name__}: {str(e)[:200]}"
    res["sec"] = round(time.time() - t0, 1)
    return res

def main():
    src, out = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    raw = open(src).read().strip()
    if raw.startswith("["):
        data = json.loads(raw)
        ids = [r["id"] if isinstance(r, dict) else r for r in data]
    else:
        ids = [l.strip() for l in raw.splitlines() if l.strip()]
    results = {}
    if os.path.exists(out):
        results = json.load(open(out))
    todo = [m for m in ids if m not in results]
    print(f"smoke: {len(todo)} to test ({len(results)} cached)", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(smoke, todo):
            results[r["id"]] = r
            flag = "PASS" if r["plain"] and r["tool"] else "FAIL"
            print(f"{flag} {r['id']} {r['sec']}s {r['error'] or ''}", flush=True)
            json.dump(results, open(out, "w"), indent=1, ensure_ascii=False)
    ok = sum(1 for r in results.values() if r["plain"] and r["tool"])
    print(f"DONE: {ok}/{len(results)} pass", flush=True)

if __name__ == "__main__":
    main()