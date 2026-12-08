"""Use a deployment clock, or the fixed epoch supplied by the release verifier."""

import os
import time


def epoch():
    configured = os.environ.get("SERVICE_EPOCH")
    return int(configured) if configured is not None else int(time.time())
