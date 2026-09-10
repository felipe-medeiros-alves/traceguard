import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from flags import enabled


def test_new_checkout_disabled_by_default():
    assert enabled("new_checkout") is False


def test_unknown_flag_defaults_false():
    assert enabled("experimental_tax") is False
