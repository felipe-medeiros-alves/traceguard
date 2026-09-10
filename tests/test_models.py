from traceguard.models import EvidenceRef, Manifest


def test_manifest_requires_case_id():
    m = Manifest.model_validate(
        {
            "case_id": "mini",
            "service": "billing",
            "window_start": "2026-08-28T12:00:00Z",
            "window_end": "2026-08-28T12:15:00Z",
            "symptoms": ["checkout 500"],
            "slo": "availability 99.9%",
            "user_impact": "checkout fails",
            "root_cause_id_hint": None,
        }
    )
    assert m.case_id == "mini"


def test_evidence_ref_span():
    ref = EvidenceRef(path="signals/app.log", start_line=1, end_line=2)
    assert ref.end_line >= ref.start_line
