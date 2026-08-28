import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from app import price


def test_price_rejects_none():
    assert price(None) == 0
