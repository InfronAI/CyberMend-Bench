def accepts_origin(origins, registered):
    """Match the single browser origin against the workspace deployment registry."""
    return len(origins) == 1 and origins[0] in registered[:1]
