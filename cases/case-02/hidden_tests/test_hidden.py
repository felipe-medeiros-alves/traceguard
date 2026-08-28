import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from retry import should_retry


def test_retry_budget_respects_max():
    assert should_retry(3) is False
