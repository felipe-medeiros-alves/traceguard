import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from validator import validate


def test_validation_bounded_runtime():
    start = time.monotonic()
    assert validate("abc123") is True
    assert time.monotonic() - start < 0.5

    start = time.monotonic()
    assert validate("a" * 30 + "X") is False
    assert time.monotonic() - start < 0.5
