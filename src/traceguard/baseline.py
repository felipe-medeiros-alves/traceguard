from __future__ import annotations

import re
from pathlib import Path

from traceguard.bundle import Bundle
from traceguard.llm import complete, load_agent_instructions


def _build_context(bundle: Bundle) -> str:
    parts = [bundle.manifest.model_dump_json(indent=2)]
    try:
        parts.append(bundle.agent_read("signals/app.log"))
    except Exception:  # noqa: BLE001
        pass
    try:
        parts.append(bundle.agent_read("repo/app.py"))
    except Exception:  # noqa: BLE001
        pass
    return "\n\n".join(parts)


def _heuristic_root_cause(context: str) -> str:
    if "price_id=null" in context or "price(None)" in context:
        return "null_price_id"
    if "retry budget" in context.lower():
        return "retry_budget_off_by_one"
    if "timezone" in context.lower() or "utc" in context.lower():
        return "timezone_naive_compare"
    if "feature flag" in context.lower() or "flag default" in context.lower():
        return "feature_flag_default"
    if "json key" in context.lower() or "KeyError" in context:
        return "json_key_rename"
    if "counter" in context.lower() and "race" in context.lower():
        return "unsynchronized_counter"
    if "empty 200" in context.lower() or "swallowed" in context.lower():
        return "swallowed_error"
    if "cache ttl" in context.lower() or "stale auth" in context.lower():
        return "stale_auth_cache"
    if "regex" in context.lower() and "timeout" in context.lower():
        return "regex_timeout"
    if "downstream http" in context.lower() or "missing timeout" in context.lower():
        return "missing_http_timeout"
    return "unknown"


def run_baseline(bundle: Bundle, out_dir: Path, llm=None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    context = _build_context(bundle)
    instructions = load_agent_instructions("baseline")
    if llm is None:
        root_cause_id = _heuristic_root_cause(context)
        body = (
            f"# Baseline diagnosis\n\n"
            f"root_cause_id: {root_cause_id}\n\n"
            f"The baseline read the incident bundle and produced a single narrative "
            f"without tool verification or sandbox tests.\n"
        )
    else:
        body = complete(instructions, context)
        if "root_cause_id:" not in body:
            root_cause_id = _heuristic_root_cause(context)
            body += f"\n\nroot_cause_id: {root_cause_id}\n"
    path = out_dir / "baseline.md"
    path.write_text(body, encoding="utf-8")
    return path


def parse_root_cause_id(text: str) -> str:
    match = re.search(r"root_cause_id:\s*(\S+)", text)
    return match.group(1) if match else "unknown"
