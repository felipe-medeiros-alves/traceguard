import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

import counter


def test_increment_is_synchronized():
    source = inspect.getsource(counter)
    assert "Lock" in source
    assert "with _lock" in source
