#!/usr/bin/env python3
"""Local adapter: fixes magpie/infron /v1/messages quirks per model.

- reasoning models whose upstream rejects reasoning_effort="none":
  inject thinking:{type:enabled,budget_tokens:N} when absent (validated: glm-4.6 etc.)
- non-reasoning models where the proxy injects reasoning params upstream
  (gpt-4o, llama-3.3, gemma-3, mistral-nemo, ...): reroute to /v1/chat/completions
  and translate request/response back to Anthropic messages shape (incl. tools, SSE).

Listens on 3426, forwards to localhost:3425. Route decision per model id is
loaded from route-map.json (produced by probing); default = passthrough.
"""
import json, os, re, threading, time
import urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = "http://localhost:3425"
KEY = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
HERE = os.path.dirname(os.path.abspath(__file__))
ROUTE_MAP_PATH = os.path.join(HERE, "exp008-route-map.json")
LOG_PATH = os.path.join(HERE, "..", "reports", "exp008-all-models", "adapter.log")

_routes = {}
_mtime = 0
_lock = threading.Lock()

def routes():
    global _routes, _mtime
    try:
        st = os.stat(ROUTE_MAP_PATH)
        if st.st_mtime != _mtime:
            with _lock:
                _routes = json.load(open(ROUTE_MAP_PATH))
                _mtime = st.st_mtime
    except FileNotFoundError:
        pass
    return _routes

def log(msg):
    try:
        with open(LOG_PATH, "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    except OSError:
        pass

UA = "claude-cli/2.0.0 (external, cli)"

def upstream_req(path, body, timeout=1800):
    req = urllib.request.Request(
        UPSTREAM + path, data=body,
        headers={"content-type": "application/json",
                 "x-api-key": KEY, "authorization": "Bearer " + KEY,
                 "user-agent": UA, "anthropic-version": "2023-06-01"})
    return urllib.request.urlopen(req, timeout=timeout)

# ---------- Anthropic <-> OpenAI translation ----------

def a2o(payload):
    """Anthropic messages request -> chat/completions request."""
    msgs = []
    sys_parts = payload.get("system")
    if isinstance(sys_parts, str):
        msgs.append({"role": "system", "content": sys_parts})
    elif isinstance(sys_parts, list):
        txt = "".join(b.get("text", "") for b in sys_parts if b.get("type") == "text")
        if txt:
            msgs.append({"role": "system", "content": txt})
    for m in payload.get("messages", []):
        role, content = m.get("role"), m.get("content")
        if isinstance(content, str):
            msgs.append({"role": role, "content": content})
            continue
        if role == "assistant":
            txt, tcs = "", []
            for b in content:
                if b.get("type") == "text":
                    txt += b.get("text", "")
                elif b.get("type") == "tool_use":
                    tcs.append({"id": b.get("id"), "type": "function",
                                "function": {"name": b.get("name"),
                                             "arguments": json.dumps(b.get("input") or {})}})
            am = {"role": "assistant", "content": txt or None}
            if tcs:
                am["tool_calls"] = tcs
            msgs.append(am)
        else:  # user: may contain tool_result blocks
            tool_msgs, txt_parts = [], []
            for b in content:
                if b.get("type") == "tool_result":
                    c = b.get("content")
                    if isinstance(c, list):
                        c = "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                    tool_msgs.append({"role": "tool", "tool_call_id": b.get("tool_use_id"),
                                      "content": c if isinstance(c, str) else json.dumps(c)})
                elif b.get("type") == "text":
                    txt_parts.append(b.get("text", ""))
            msgs.extend(tool_msgs)
            if txt_parts:
                msgs.append({"role": "user", "content": "".join(txt_parts)})
    out = {"model": payload.get("model"), "messages": msgs,
           "max_tokens": payload.get("max_tokens", 4096)}
    for k in ("temperature", "top_p", "stop_sequences", "stream"):
        if k in payload:
            out["stop" if k == "stop_sequences" else k] = payload[k]
    if payload.get("tools"):
        out["tools"] = [{"type": "function",
                         "function": {"name": t.get("name"),
                                      "description": t.get("description", ""),
                                      "parameters": t.get("input_schema") or {"type": "object", "properties": {}}}}
                        for t in payload["tools"]]
        tc = payload.get("tool_choice")
        if isinstance(tc, dict):
            if tc.get("type") == "auto":
                out["tool_choice"] = "auto"
            elif tc.get("type") == "any":
                out["tool_choice"] = "required"
            elif tc.get("type") == "tool":
                out["tool_choice"] = {"type": "function", "function": {"name": tc.get("name")}}
    return out

def o2a(resp, model):
    """chat/completions response -> Anthropic messages response."""
    ch = (resp.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    content = []
    if msg.get("content"):
        content.append({"type": "text", "text": msg["content"]})
    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") or {}
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except (ValueError, TypeError):
            args = {"_raw": fn.get("arguments")}
        content.append({"type": "tool_use", "id": tc.get("id") or "toolu_adapter",
                        "name": fn.get("name"), "input": args})
    fr = ch.get("finish_reason")
    stop = {"stop": "end_turn", "tool_calls": "tool_use", "length": "max_tokens",
            "content_filter": "refusal"}.get(fr, "end_turn")
    u = resp.get("usage") or {}
    return {"id": resp.get("id") or "msg_adapter", "type": "message", "role": "assistant",
            "model": model, "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": u.get("prompt_tokens", 0),
                      "output_tokens": u.get("completion_tokens", 0)}}

def o2a_sse_line(data, model, state):
    """One chat/completions stream chunk -> list of Anthropic SSE events."""
    evs = []
    if not state.get("started"):
        state["started"] = True
        evs.append(("message_start", {"type": "message_start", "message": {
            "id": "msg_adapter", "type": "message", "role": "assistant", "model": model,
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 0, "output_tokens": 0}}}))
    ch = (data.get("choices") or [{}])[0]
    delta = ch.get("delta") or {}
    if delta.get("content"):
        if state.get("text_idx") is None:
            state["text_idx"] = state["next_idx"]
            state["next_idx"] += 1
            evs.append(("content_block_start", {"type": "content_block_start",
                        "index": state["text_idx"], "content_block": {"type": "text", "text": ""}}))
        evs.append(("content_block_delta", {"type": "content_block_delta",
                    "index": state["text_idx"],
                    "delta": {"type": "text_delta", "text": delta["content"]}}))
    for tc in delta.get("tool_calls") or []:
        i = tc.get("index", 0)
        key = f"tc{i}"
        if key not in state:
            if state.get("text_idx") is not None and not state.get("text_closed"):
                evs.append(("content_block_stop", {"type": "content_block_stop", "index": state["text_idx"]}))
                state["text_closed"] = True
            idx = state["next_idx"]; state["next_idx"] += 1
            state[key] = {"idx": idx, "args": ""}
            fn = tc.get("function") or {}
            evs.append(("content_block_start", {"type": "content_block_start", "index": idx,
                        "content_block": {"type": "tool_use", "id": tc.get("id") or f"toolu_{i}",
                                          "name": fn.get("name") or "", "input": {}}}))
        fn = tc.get("function") or {}
        if fn.get("arguments"):
            state[key]["args"] += fn["arguments"]
            evs.append(("content_block_delta", {"type": "content_block_delta",
                        "index": state[key]["idx"],
                        "delta": {"type": "input_json_delta", "partial_json": fn["arguments"]}}))
    if ch.get("finish_reason"):
        if state.get("text_idx") is not None and not state.get("text_closed"):
            evs.append(("content_block_stop", {"type": "content_block_stop", "index": state["text_idx"]}))
            state["text_closed"] = True
        for k, v in state.items():
            if k.startswith("tc") and isinstance(v, dict) and not v.get("closed"):
                evs.append(("content_block_stop", {"type": "content_block_stop", "index": v["idx"]}))
                v["closed"] = True
        stop = {"stop": "end_turn", "tool_calls": "tool_use", "length": "max_tokens"}.get(ch["finish_reason"], "end_turn")
        evs.append(("message_delta", {"type": "message_delta",
                    "delta": {"stop_reason": stop, "stop_sequence": None},
                    "usage": {"output_tokens": (data.get("usage") or {}).get("completion_tokens", 0)}}))
        evs.append(("message_stop", {"type": "message_stop"}))
        state["done"] = True
    return evs

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # pass through model catalog etc.
        try:
            with upstream_req(self.path, None) as r:
                body = r.read()
            self._send(200, body)
        except urllib.error.HTTPError as e:
            self._send(e.code, e.read())
        except Exception as e:
            self._send(502, json.dumps({"error": {"message": str(e)}}).encode())

    def do_POST(self):
        n = int(self.headers.get("content-length", 0))
        raw = self.rfile.read(n)
        if not self.path.startswith("/v1/messages"):
            try:
                with upstream_req(self.path, raw) as r:
                    body = r.read()
                self._send(200, body)
            except urllib.error.HTTPError as e:
                self._send(e.code, e.read())
            return
        try:
            payload = json.loads(raw)
        except ValueError:
            self._send(400, b'{"error":{"message":"bad json"}}')
            return
        mid = payload.get("model", "")
        route = routes().get(mid, {})
        mode = route.get("mode", "passthrough")
        try:
            if mode == "cc":
                self.handle_cc(payload)
            else:
                if mode == "thinking" and "thinking" not in payload:
                    budget = route.get("budget", 2048)
                    payload["thinking"] = {"type": "enabled", "budget_tokens": budget}
                    payload["max_tokens"] = max(payload.get("max_tokens", 0), budget + 1024)
                    raw = json.dumps(payload).encode()
                self.handle_passthrough(raw)
        except urllib.error.HTTPError as e:
            body = e.read()
            log(f"{mid} {mode} HTTP {e.code}: {body[:150]!r}")
            try:
                self._send(e.code, body)
            except (BrokenPipeError, ConnectionResetError):
                pass
        except Exception as e:
            log(f"{mid} {mode} ERR {type(e).__name__}: {e}")
            try:
                self._send(502, json.dumps({"type": "error", "error": {"type": "api_error", "message": str(e)}}).encode())
            except (BrokenPipeError, ConnectionResetError):
                pass

    def handle_passthrough(self, raw):
        with upstream_req("/v1/messages", raw) as r:
            ctype = r.headers.get("content-type", "application/json")
            if "text/event-stream" in ctype:
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.send_header("cache-control", "no-cache")
                self.send_header("transfer-encoding", "chunked")
                self.end_headers()
                while True:
                    chunk = r.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(hex(len(chunk))[2:].encode() + b"\r\n" + chunk + b"\r\n")
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
            else:
                body = r.read()
                self._send(200, body)

    def handle_cc(self, payload):
        model = payload.get("model")
        stream = bool(payload.get("stream"))
        oreq = a2o(payload)
        oreq["stream"] = stream
        raw = json.dumps(oreq).encode()
        with upstream_req("/v1/chat/completions", raw) as r:
            if not stream:
                resp = json.loads(r.read())
                self._send(200, json.dumps(o2a(resp, model)).encode())
                return
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.send_header("cache-control", "no-cache")
            self.send_header("transfer-encoding", "chunked")
            self.end_headers()
            state = {"next_idx": 0, "text_idx": None}
            buf = b""
            def emit(evs):
                out = b""
                for name, data in evs:
                    out += f"event: {name}\ndata: {json.dumps(data)}\n\n".encode()
                if out:
                    self.wfile.write(hex(len(out))[2:].encode() + b"\r\n" + out + b"\r\n")
                    self.wfile.flush()
            while True:
                chunk = r.read(1024)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.strip()
                    if not line.startswith(b"data:"):
                        continue
                    data = line[5:].strip()
                    if data == b"[DONE]":
                        if not state.get("done"):
                            emit([("message_stop", {"type": "message_stop"})])
                        continue
                    try:
                        d = json.loads(data)
                    except ValueError:
                        continue
                    emit(o2a_sse_line(d, model, state))
            self.wfile.write(b"0\r\n\r\n")

def main():
    port = int(os.environ.get("ADAPTER_PORT", "3426"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    log(f"adapter listening on {port}")
    print(f"adapter listening on {port}", flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    main()