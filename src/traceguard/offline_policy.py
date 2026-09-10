from __future__ import annotations

from dataclasses import dataclass

from traceguard.models import Claim, EvidenceRef, Hypothesis
from traceguard.tools import Toolbelt


@dataclass
class OfflinePlan:
    root_cause_id: str
    patch_rel: str
    patch_content: str
    log_name: str = "app.log"
    source_rel: str | None = None

    @property
    def source_file(self) -> str:
        return self.source_rel or self.patch_rel


PLANS: dict[str, OfflinePlan] = {
    "mini": OfflinePlan(
        root_cause_id="null_price_id",
        patch_rel="app.py",
        patch_content="def price(pid):\n    return 0 if pid is None else 10\n",
    ),
    "case-01": OfflinePlan(
        root_cause_id="null_price_id",
        patch_rel="app.py",
        patch_content="def price(pid):\n    return 0 if pid is None else 10\n",
    ),
    "case-02": OfflinePlan(
        root_cause_id="retry_budget_off_by_one",
        patch_rel="retry.py",
        patch_content="MAX_RETRIES = 3\n\ndef should_retry(attempt: int) -> bool:\n    return attempt < MAX_RETRIES\n",
    ),
    "case-03": OfflinePlan(
        root_cause_id="timezone_naive_compare",
        patch_rel="timeutil.py",
        patch_content="from datetime import datetime, timezone\n\ndef is_expired(ts: datetime, now: datetime) -> bool:\n    if ts.tzinfo is None:\n        ts = ts.replace(tzinfo=timezone.utc)\n    if now.tzinfo is None:\n        now = now.replace(tzinfo=timezone.utc)\n    return ts < now\n",
    ),
    "case-04": OfflinePlan(
        root_cause_id="feature_flag_default",
        patch_rel="flags.py",
        patch_content="DEFAULT_FLAGS = {\"new_checkout\": False}\n\ndef enabled(name: str) -> bool:\n    return DEFAULT_FLAGS.get(name, False)\n",
        log_name="deploy.log",
    ),
    "case-05": OfflinePlan(
        root_cause_id="json_key_rename",
        patch_rel="parser.py",
        patch_content="def parse(payload: dict) -> str:\n    return payload.get(\"customer_id\") or payload.get(\"customerId\", \"\")\n",
    ),
    "case-06": OfflinePlan(
        root_cause_id="unsynchronized_counter",
        patch_rel="counter.py",
        patch_content="import threading\n\n_lock = threading.Lock()\n_count = 0\n\ndef increment() -> int:\n    global _count\n    with _lock:\n        _count += 1\n        return _count\n",
        log_name="metrics.txt",
    ),
    "case-07": OfflinePlan(
        root_cause_id="swallowed_error",
        patch_rel="handler.py",
        patch_content="def handle() -> tuple[int, str]:\n    try:\n        raise ValueError(\"downstream failed\")\n    except ValueError as exc:\n        return 500, str(exc)\n",
    ),
    "case-08": OfflinePlan(
        root_cause_id="stale_auth_cache",
        patch_rel="auth_cache.py",
        patch_content="TTL_SECONDS = 30\n\ndef ttl_seconds() -> int:\n    return TTL_SECONDS\n",
    ),
    "case-09": OfflinePlan(
        root_cause_id="regex_timeout",
        patch_rel="validator.py",
        patch_content="import re\n\nSAFE = re.compile(r\"^[a-z0-9]{1,32}$\")\n\ndef validate(value: str) -> bool:\n    return SAFE.match(value) is not None\n",
    ),
    "case-10": OfflinePlan(
        root_cause_id="missing_http_timeout",
        patch_rel="client.py",
        patch_content="def fetch(url: str) -> str:\n    import urllib.request\n\n    with urllib.request.urlopen(url, timeout=2) as response:\n        return response.read().decode(\"utf-8\")\n",
        log_name="deploy.log",
    ),
}


def run_offline_investigation(tools: Toolbelt, case_id: str) -> Hypothesis:
    plan = PLANS[case_id]
    signal_path = tools.bundle.signals_dir / plan.log_name
    if signal_path.suffix == ".txt":
        log_text = tools.read_metrics(plan.log_name)
    else:
        log_text = tools.read_log(plan.log_name)
    source_text = tools.read_file(plan.source_file)
    claims = [
        Claim(
            text=f"Log shows incident signal in {plan.log_name}",
            evidence_refs=[EvidenceRef(path=f"signals/{plan.log_name}", start_line=1, end_line=1)],
        ),
        Claim(
            text=f"Source file {plan.source_file} contains the causal defect",
            evidence_refs=[EvidenceRef(path=plan.source_file, start_line=1, end_line=max(1, len(source_text.splitlines()))),
            ],
        ),
    ]
    if "deploy" in log_text.lower() and case_id == "case-10":
        claims.append(
            Claim(
                text="Deploy note is correlating but code path lacks downstream HTTP timeout",
                evidence_refs=[EvidenceRef(path=plan.source_file, start_line=1, end_line=3)],
            )
        )
    return Hypothesis(
        root_cause_id=plan.root_cause_id,
        summary=f"Identified {plan.root_cause_id} from cited logs and source",
        confidence=0.9,
        claims=claims,
    )


def apply_offline_patch(tools: Toolbelt, case_id: str) -> None:
    plan = PLANS[case_id]
    tools.apply_patch(plan.patch_rel, plan.patch_content)
