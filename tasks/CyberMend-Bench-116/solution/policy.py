def permitted(required, granted):
    """Decide whether the account can run an operation in the published catalog."""
    return bool(required) and set(required).issubset(granted)
