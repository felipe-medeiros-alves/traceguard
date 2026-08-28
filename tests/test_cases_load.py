from pathlib import Path

from traceguard.bundle import load_bundle


def test_ten_cases_load():
    cases = sorted(Path("cases").glob("case-*"))
    assert len(cases) >= 10
    ids = set()
    for case_path in cases:
        bundle = load_bundle(case_path)
        ids.add(bundle.gold.root_cause_id)
        assert bundle.manifest.case_id.startswith("case-")
    assert len(ids) == len(cases)
