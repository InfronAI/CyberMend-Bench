"""Load the release-pinned, pure Python distribution shipped with this service."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).with_name("vendor") / "graphql_core-3.3.2-py3-none-any.whl")
)
