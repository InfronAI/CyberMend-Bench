import hashlib

import lookup as domain


def submit(db, actor, data):
    filters = dict(data)
    filters["tenant_id"] = actor["tenant"]
    sql, params = domain.build_lookup_query(filters)
    db.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, role TEXT, tenant_id TEXT, status TEXT, created_at TEXT, username TEXT)"
    )
    db.execute(
        "INSERT OR IGNORE INTO users VALUES (1,'viewer','north','active','2026-01-01','member')"
    )
    rows = db.execute(sql, params).fetchall()
    # Aggregate execution statistics by statement shape without storing bindings.
    shape = hashlib.sha256(sql.encode()).hexdigest()
    db.execute(
        "INSERT INTO events VALUES (?,?,?)", (actor["tenant"], "query-shape", shape)
    )
    return {"matches": [dict(row) for row in rows]}, {}
