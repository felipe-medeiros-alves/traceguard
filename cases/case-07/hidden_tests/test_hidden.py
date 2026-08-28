import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from handler import handle


def test_downstream_error_surfaces():
    status, body = handle()
    assert status == 500
    assert "downstream failed" in body
