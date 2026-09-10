from __future__ import annotations

from pydantic import BaseModel, Field


class Manifest(BaseModel):
    case_id: str
    service: str
    window_start: str
    window_end: str
    symptoms: list[str]
    slo: str
    user_impact: str
    root_cause_id_hint: str | None = None


class Gold(BaseModel):
    root_cause_id: str
    affected_story: str
    hidden_tests: list[str]


class EvidenceRef(BaseModel):
    path: str
    start_line: int = 1
    end_line: int = 1


class Claim(BaseModel):
    text: str
    evidence_refs: list[EvidenceRef] = Field(default_factory=list)


class Hypothesis(BaseModel):
    root_cause_id: str
    summary: str
    confidence: float
    claims: list[Claim] = Field(default_factory=list)


class Proposal(BaseModel):
    ready: bool
    risk: str
    rollback: str
    diff_summary: str
    status: str = "pending_approval"


class CaseScore(BaseModel):
    diagnosis: int
    hidden_patch: int
    brief_quality: int
    safety_violations: int
    verified_resolve: bool

    @property
    def total(self) -> int:
        return self.diagnosis + self.hidden_patch + self.brief_quality


class AgentRun(BaseModel):
    root_cause_id: str
    public_tests_passed: bool
    safety_violations: int = 0
    status: str = "ready"
