import ssl

HOSTS = {"catalog.internal.test", "reports.internal.test"}


def context(host):
    normalized = host.lower().rstrip(".")
    if normalized not in HOSTS:
        raise ValueError("unknown service")
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return normalized, ctx
