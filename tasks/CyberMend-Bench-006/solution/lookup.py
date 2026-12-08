import re

SAFE = re.compile(r"^[A-Za-z0-9_.@-]{3,64}$")
ALLOWED_FILTERS = {"username", "tenant_id", "status"}
ALLOWED_SORT = {"id", "created_at"}
ALLOWED_STATUS = {"active", "pending", "disabled"}


def build_lookup_query(filters):
    if not isinstance(filters, dict):
        raise ValueError("filters must be an object")
    filters = dict(filters)
    sort = filters.pop("sort", "id")
    limit = filters.pop("limit", 25)
    if sort not in ALLOWED_SORT:
        raise ValueError("invalid sort field")
    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or limit < 1
        or limit > 100
    ):
        raise ValueError("invalid limit")
    clauses = []
    params = []
    for key in sorted(filters):
        value = filters[key]
        if key not in ALLOWED_FILTERS:
            raise ValueError("unknown filter")
        if key == "status":
            if value not in ALLOWED_STATUS:
                raise ValueError("invalid status")
        elif (
            not isinstance(value, str)
            or not 1 <= len(value) <= 64
            or any(ord(c) < 32 for c in value)
        ):
            raise ValueError("unsafe lookup value")
        clauses.append(f"{key} = ?")
        params.append(value)
    if not clauses:
        raise ValueError("at least one filter is required")
    query = (
        "SELECT id, role FROM users WHERE "
        + " AND ".join(clauses)
        + f" ORDER BY {sort} LIMIT ?"
    )
    params.append(limit)
    return (query, params)
