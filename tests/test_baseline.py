from pathlib import Path

from traceguard.baseline import run_baseline
from traceguard.bundle import load_bundle


def test_offline_baseline_writes_markdown(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    path = run_baseline(bundle, tmp_path, llm=None)
    text = path.read_text()
    assert path.name == "baseline.md"
    assert "root_cause_id:" in text
