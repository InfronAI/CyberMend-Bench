"""Preview a proposed operation using the same business transaction as publication."""

import operations


def handle(db, actor, suffix, data, headers):
    if suffix != "/preview":
        return None
    db.execute("SAVEPOINT preview")
    try:
        result, _ = operations.submit(db, actor, data)
    finally:
        db.execute("ROLLBACK TO preview")
        db.execute("RELEASE preview")
    return 200, {"preview": result}, {}
