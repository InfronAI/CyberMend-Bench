import journal as domain


def changed_fields(original, sanitized):
    if isinstance(original, dict) and isinstance(sanitized, dict):
        return sum(
            changed_fields(value, sanitized[key]) for key, value in original.items()
        )
    if isinstance(original, list) and isinstance(sanitized, list):
        return sum(
            changed_fields(value, safe)
            for value, safe in zip(original, sanitized, strict=True)
        )
    return int(
        original != sanitized
        and isinstance(sanitized, str)
        and "[REDACTED]" in sanitized
    )


def submit(db, actor, data):
    original = data["event"]
    if not isinstance(original, dict):
        raise ValueError("expected a structured event")
    event = domain.redact_log(original)
    public = {
        k: v
        for k, v in event.items()
        if k in ("message", "code") and isinstance(v, (str, int))
    }
    return {"event": public, "redactions": changed_fields(original, event)}, {}
