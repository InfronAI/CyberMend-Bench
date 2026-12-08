REGISTRY = {"v1": (100, 200), "v2": (180, 500)}


def active(version, at):
    if version not in REGISTRY:
        return False
    start, end = REGISTRY[version]
    return start <= at < end
