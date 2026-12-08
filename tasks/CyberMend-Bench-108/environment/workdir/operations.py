import provenance as domain
import json
from pathlib import Path


def submit(db, actor, data):
    releases = json.loads(Path(__file__).with_name("release_manifest.json").read_text())
    record = releases[data.get("channel", "stable")]
    digest = domain.verify(
        record["repository"], record["digest"], data["artifact"].encode()
    )
    return {"digest": digest, "state": "approved"}, {}
