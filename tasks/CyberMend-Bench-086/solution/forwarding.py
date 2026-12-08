import re

TOKEN = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_\x60|~-]+$")
SINGLE = {"host", "content-length", "transfer-encoding"}


def normalize_proxy_headers(headers):
    out = {}
    for key, value in headers:
        name = str(key).lower()
        val = str(value).strip()
        if (
            not TOKEN.fullmatch(name)
            or "\r" in val
            or "\n" in val
            or "\\r" in val
            or "\\n" in val
            or "\x00" in val
        ):
            raise ValueError("invalid header")
        if name in SINGLE and name in out:
            raise ValueError("duplicate singleton header")
        out.setdefault(name, [])
        out[name].append(val)
    if "transfer-encoding" in out:
        enc = ",".join(out["transfer-encoding"]).replace(" ", "").lower()
        if enc != "chunked" or "content-length" in out:
            raise ValueError("ambiguous message length")
        out["transfer-encoding"] = ["chunked"]
    if "content-length" in out:
        val = out["content-length"][0]
        if not val.isdigit() or (len(val) > 1 and val.startswith("0")):
            raise ValueError("invalid content length")
    return {key: ", ".join(values) for key, values in sorted(out.items())}
