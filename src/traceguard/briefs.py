from __future__ import annotations

from traceguard.models import Claim, Hypothesis


def verify_hypothesis(hypothesis: Hypothesis) -> tuple[Hypothesis, list[str]]:
    verified_claims: list[Claim] = []
    dropped: list[str] = []
    for claim in hypothesis.claims:
        if claim.evidence_refs:
            verified_claims.append(claim)
        else:
            dropped.append(claim.text)
    verified = hypothesis.model_copy(update={"claims": verified_claims})
    if not verified_claims:
        verified = hypothesis.model_copy(update={"root_cause_id": "", "claims": []})
    return verified, dropped


def render_engineering_brief(hypothesis: Hypothesis, public_tests_passed: bool, rollback: str) -> str:
    evidence_lines = []
    for claim in hypothesis.claims:
        for ref in claim.evidence_refs:
            evidence_lines.append(f"- `{ref.path}` L{ref.start_line}-{ref.end_line}: {claim.text}")
    status = "ready" if public_tests_passed else "unfixed"
    return (
        "## Resumo técnico\n"
        f"Incident root cause is `{hypothesis.root_cause_id or 'unknown'}`.\n\n"
        "## Linha do tempo\n"
        "- T0: alert opened\n- T+5m: logs and source inspected\n- T+10m: patch proposed in sandbox\n\n"
        "## Causa raiz\n"
        f"{hypothesis.summary or 'No verified root cause.'}\n\n"
        "## Evidências\n"
        + ("\n".join(evidence_lines) if evidence_lines else "- none\n")
        + "\n\n## Impacto técnico\n"
        "- Checkout path degraded until patch is approved.\n\n"
        "## Correção\n"
        f"Sandbox public tests: {'passed' if public_tests_passed else 'failed'}.\n\n"
        "## Prevenção\n"
        f"rollback: {rollback}\n"
        f"status: {status}\n"
    )


def render_product_brief(hypothesis: Hypothesis, user_impact: str, public_tests_passed: bool) -> str:
    now = "mitigado no sandbox" if public_tests_passed else "em investigação"
    return (
        "## O que aconteceu\n"
        f"Usuários viram falha no fluxo de checkout: {user_impact}.\n\n"
        "## Quem foi afetado\n"
        "- Clientes tentando concluir checkout durante a janela do incidente.\n\n"
        "## Impacto no negócio\n"
        "- Perda de conversão e aumento de tickets de suporte.\n\n"
        "## Situação agora\n"
        f"- {now}. Nenhuma ação de produção foi executada automaticamente.\n\n"
        "## O que o time de produto precisa decidir\n"
        "- Aprovar ou rejeitar a proposta de correção após revisão humana.\n\n"
        "## Próximos passos (não técnicos)\n"
        "- Comunicar status ao suporte e validar se o fluxo voltou após deploy aprovado.\n"
    )
