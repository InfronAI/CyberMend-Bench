import policy_document as domain
import json
import history


def submit(db, actor, data):
    policy = domain.load_policy(data["document"])
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
        (actor["tenant"], "active-policy", json.dumps(policy)),
    )
    revision = history.publish(db, actor, policy)
    return {"rules": len(policy["rules"]), "version": policy["version"], "revision": revision}, {}
