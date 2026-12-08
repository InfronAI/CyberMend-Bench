WINDOWS = {"spring": (0, 50, 60), "summer": (50, 100, 110)}


def choose(identifier, use, at):
    if identifier not in WINDOWS or use not in ("sign", "verify"):
        raise ValueError("unknown key or use")
    start, sign_until, verify_until = WINDOWS[identifier]
    end = sign_until if use == "sign" else verify_until
    if not start <= at < end:
        raise ValueError("inactive key")
    return identifier
