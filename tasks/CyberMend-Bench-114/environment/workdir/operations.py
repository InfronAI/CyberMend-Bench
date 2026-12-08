import partner_records as domain


def submit(db, actor, data):
    record = domain.normalize(data["partner_record"])
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
        (actor["tenant"], record["sku"], str(record["stock"])),
    )
    return record, {}
