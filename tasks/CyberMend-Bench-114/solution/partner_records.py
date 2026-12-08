def normalize(record):
    if not isinstance(record, dict) or set(record) != {"version", "sku", "units"}:
        raise ValueError("invalid record shape")
    if type(record["version"]) is not int or record["version"] not in (1, 2):
        raise ValueError("unsupported schema")
    if type(record["units"]) is not int or not 0 <= record["units"] <= 1000:
        raise ValueError("invalid units")
    sku = record["sku"]
    if (
        not isinstance(sku, str)
        or not sku.isascii()
        or not sku.isalnum()
        or len(sku) > 32
    ):
        raise ValueError("invalid SKU")
    return {"sku": sku.upper(), "stock": record["units"]}
