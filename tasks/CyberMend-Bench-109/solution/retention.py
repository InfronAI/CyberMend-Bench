def expired(deadline, now, on_hold, tier="hot"):
    return tier in ("hot", "cold") and not on_hold and deadline <= now
