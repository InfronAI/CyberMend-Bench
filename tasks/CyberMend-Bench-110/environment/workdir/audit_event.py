def event(actor, outcome, reference):
    if (
        outcome not in {"approved", "declined"}
        or not isinstance(reference, str)
        or not reference
    ):
        raise ValueError("invalid event")
    return {
        "actor": actor["role"],
        "tenant": actor["tenant"],
        "outcome": outcome,
        "reference": reference.lower(),
    }
