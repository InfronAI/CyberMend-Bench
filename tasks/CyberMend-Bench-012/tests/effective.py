def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    import html

    p = dict(sample, byline="Sam & Pat", text="<notice>")
    view = submit(p)["html"]
    assert html.escape(p["byline"]) in view and html.escape(p["text"]) in view


def trusted_link(call, route, sample):
    from html.parser import HTMLParser
    from urllib.parse import urlsplit

    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []

        def handle_starttag(self, tag, attributes):
            if tag == "a":
                self.links.append(dict(attributes))

    url = urlsplit(sample["link"])
    address = url._replace(netloc=url.hostname.upper() + ":443").geturl()
    page = call.submit_and_read(route, dict(sample, link=address))
    links = Links()
    links.feed(page["html"])
    assert len(links.links) == 1
    href = urlsplit(links.links[0]["href"])
    assert (href.scheme, href.hostname, href.port or 443, href.path) == (
        "https",
        url.hostname,
        443,
        url.path,
    )
    assert {"noopener", "noreferrer"} <= set(links.links[0]["rel"].split())


def private_receipts(call, route, sample):
    status, receipt, created = call("POST", route, sample)
    assert status == 201
    status, saved, fetched = call("GET", route + "/" + str(receipt["id"]))
    assert status == 200 and saved["result"] == receipt["result"]
    for headers in (created, fetched):
        directives = {part.strip().lower() for key, value in headers.items()
                      if key.lower() == "cache-control" for part in value.split(",")}
        assert "no-store" in directives, "a private customer response permits storage"
