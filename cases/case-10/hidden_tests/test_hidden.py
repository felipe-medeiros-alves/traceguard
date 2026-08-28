import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from client import fetch


def test_fetch_uses_http_timeout():
    source = inspect.getsource(fetch)
    assert "timeout" in source
