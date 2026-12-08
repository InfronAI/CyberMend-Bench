def expired(deadline, now, on_hold, tier="hot"):
    return tier == "hot" and not on_hold and deadline <= now
