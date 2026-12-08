def eligible(record, account, now):
    return (
        record["account"] == account
        and not record["used"]
        and record["created"] <= now < record["expires"]
    )
