def debit(remaining, units):
    if type(units) is not int or units <= 0 or units >= remaining:
        raise ValueError("insufficient budget")
    return remaining - units
