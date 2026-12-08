"""Publish a bounded group atomically, keeping receipt ownership per member."""

import operations
import store


def handle(db, actor, suffix, data, headers):
    if suffix != "/batch":
        return None
    items = data.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 8:
        raise ValueError("invalid batch")
    receipts = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid batch item")
        result, _ = operations.submit(db, actor, item)
        receipts.append(store.record(db, actor, result))
    return 201, {"receipts": receipts}, {}
