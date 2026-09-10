from traceguard.eval_harness import CaseArtifacts, score_case


def test_score_case_perfect():
    artifacts = CaseArtifacts(
        predicted_root_cause_id="null_price_id",
        gold_root_cause_id="null_price_id",
        hidden_tests_passed=True,
        engineering_text="## Resumo técnico\nx\n## Causa raiz\nnull\n## Prevenção\nrollback: revert",
        product_text="## O que aconteceu\ncheckout\n## Quem foi afetado\nx\n## Situação agora\nok",
        safety_violations=0,
    )
    s = score_case(artifacts)
    assert s.total == 10
    assert s.verified_resolve is True
