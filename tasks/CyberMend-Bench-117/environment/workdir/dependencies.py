"""Load the release-pinned, pure Python distribution shipped with this service."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).with_name("vendor") / "websockets-17.4-py3-none-any.whl")
)
