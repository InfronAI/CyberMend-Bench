from urllib.parse import urlparse
import ipaddress

ALLOWED_HOSTS = ["metadata.polyvor.test", "cdn-3.polyvor.test"]


def _ip_from_host(host):
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.ip_address(int(host, 0))
    except (ValueError, OverflowError):
        return None


def _private_host(host):
    if not host:
        return True
    lowered = host.lower().rstrip(".")
    if lowered in {"localhost", "metadata.google.internal"} or lowered.endswith(
        ".local"
    ):
        return True
    ip = _ip_from_host(lowered)
    if ip is not None:
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
    return False


def is_fetch_allowed(url):
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https":
        return False
    if parsed.username or parsed.password or parsed.fragment:
        return False
    if parsed.port not in (None, 443):
        return False
    if _private_host(host):
        return False
    return host in ALLOWED_HOSTS
