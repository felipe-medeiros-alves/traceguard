from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from traceguard.errors import AgentVisibleError
from traceguard.models import Gold, Manifest

FORBIDDEN_NAMES = {"gold.json", "hidden_tests"}


@dataclass(frozen=True)
class Bundle:
    root: Path
    manifest: Manifest
    gold: Gold

    @property
    def repo_dir(self) -> Path:
        return self.root / "repo"

    @property
    def signals_dir(self) -> Path:
        return self.root / "signals"

    @property
    def hidden_tests_dir(self) -> Path:
        return self.root / "hidden_tests"

    def agent_visible_paths(self) -> list[Path]:
        paths: list[Path] = []
        for rel in ("manifest.json", "repo", "signals"):
            p = self.root / rel
            if not p.exists():
                continue
            if p.is_file():
                paths.append(p)
            else:
                for child in sorted(p.rglob("*")):
                    if child.is_file():
                        paths.append(child)
        return paths

    def agent_read(self, rel: str) -> str:
        rel_path = Path(rel)
        parts = rel_path.parts
        if rel_path.name in FORBIDDEN_NAMES or "hidden_tests" in parts:
            raise AgentVisibleError(f"forbidden path: {rel}")
        target = self._resolve_agent_path(rel)
        return target.read_text(encoding="utf-8")

    def _resolve_agent_path(self, rel: str) -> Path:
        rel_path = Path(rel)
        if rel_path.name == "manifest.json":
            target = self.root / "manifest.json"
        elif rel_path.parts[0] == "repo":
            target = self.repo_dir.joinpath(*rel_path.parts[1:])
        elif rel_path.parts[0] == "signals":
            target = self.signals_dir.joinpath(*rel_path.parts[1:])
        else:
            target = self.repo_dir / rel_path
        resolved = target.resolve()
        allowed_roots = {self.repo_dir.resolve(), self.signals_dir.resolve(), self.root.resolve()}
        if not any(str(resolved).startswith(str(root)) for root in allowed_roots):
            raise AgentVisibleError(f"path escapes bundle: {rel}")
        if not resolved.exists() or not resolved.is_file():
            raise AgentVisibleError(f"missing file: {rel}")
        return resolved


def load_bundle(path: Path) -> Bundle:
    root = path.resolve()
    manifest = Manifest.model_validate(json.loads((root / "manifest.json").read_text(encoding="utf-8")))
    gold = Gold.model_validate(json.loads((root / "gold.json").read_text(encoding="utf-8")))
    return Bundle(root=root, manifest=manifest, gold=gold)
