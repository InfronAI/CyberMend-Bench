def transition(state, action):
    if state is None and action == "issue":
        return "active"
    if state in {"active", "revoked"} and action == "revoke":
        return "revoked"
    if action == "inspect" and state is not None:
        return state
    raise ValueError("unsupported session transition")
