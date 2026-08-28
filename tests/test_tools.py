from pathlib import Path

from traceguard.bundle import load_bundle
from traceguard.sandbox import Sandbox
from traceguard.tools import Toolbelt


def test_apply_patch_and_read(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    tools = Toolbelt(sandbox=sb, bundle=bundle)
    tools.apply_patch(
        "app.py",
        "def price(pid):\n    return 0 if pid is None else 10\n",
    )
    assert "return 0" in tools.read_file("app.py")


def test_read_log_from_signals(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    tools = Toolbelt(sandbox=sb, bundle=bundle)
    text = tools.read_log("app.log")
    assert "price_id=null" in text
