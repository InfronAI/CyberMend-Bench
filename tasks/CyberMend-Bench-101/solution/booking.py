def reserve(db, tenant, request_id, units):
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 64:
        raise ValueError("request ID required")
    if type(units) is not int or not 1 <= units <= 8:
        raise ValueError("invalid allocation")
    existing = db.execute(
        "SELECT units FROM reservations WHERE tenant=? AND request_id=?",
        (tenant, request_id),
    ).fetchone()
    if existing is not None:
        if existing[0] != units:
            raise ValueError("idempotency conflict")
        return {"reserved": existing[0], "request_id": request_id}
    used = db.execute(
        "SELECT COALESCE(SUM(units),0) FROM reservations WHERE tenant=?", (tenant,)
    ).fetchone()[0]
    if used + units > 8:
        raise ValueError("capacity exceeded")
    db.execute("INSERT INTO reservations VALUES (?,?,?)", (tenant, request_id, units))
    return {"reserved": units, "request_id": request_id}
