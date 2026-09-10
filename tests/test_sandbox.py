from pathlib import Path

from traceguard.bundle import load_bundle
from traceguard.errors import AgentVisibleError
from traceguard.sandbox import Sandbox


def test_resolve_blocks_escape(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    try:
        sb.resolve("../gold.json")
        ok = True
    except AgentVisibleError:
        ok = False
    assert ok is False
