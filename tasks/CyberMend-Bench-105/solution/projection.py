FIELDS = {
    "viewer": ("name",),
    "editor": ("name", "email"),
    "owner": ("name", "email", "billing_ref"),
}


def project(row, tenant, role):
    if row["tenant"] != tenant or role not in FIELDS:
        raise PermissionError("contact unavailable")
    return {key: row[key] for key in FIELDS[role]}
