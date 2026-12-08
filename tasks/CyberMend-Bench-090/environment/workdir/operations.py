import http.client
import json
import origin
import forwarding as domain


def start_backend():
    global upstream
    upstream = origin.start()


def submit(db, actor, data):
    languages = data["languages"]
    if not isinstance(languages, list) or not 1 <= len(languages) <= 5:
        raise ValueError("language preferences required")
    fields = domain.normalize_proxy_headers(
        [("Accept-Language", lang) for lang in languages[:1]]
    )
    client = http.client.HTTPConnection("127.0.0.1", upstream.server_port, timeout=2)
    try:
        client.request("GET", "/catalog", headers=fields)
        reply = client.getresponse()
        if reply.status != 200:
            raise ValueError("origin unavailable")
        return json.loads(reply.read()), {"Vary": "Accept-Language"}
    finally:
        client.close()
