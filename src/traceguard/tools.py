from __future__ import annotations

import re
from dataclasses import dataclass

from traceguard.bundle import Bundle
from traceguard.errors import AgentVisibleError
from traceguard.sandbox import Sandbox


@dataclass
class Toolbelt:
    sandbox: Sandbox
    bundle: Bundle

    def list_files(self) -> list[str]:
        files: list[str] = []
        for path in sorted(self.sandbox.root.rglob("*")):
            if path.is_file() and path.name != ".gitkeep":
                files.append(str(path.relative_to(self.sandbox.root)))
        for path in sorted(self.bundle.signals_dir.rglob("*")):
            if path.is_file():
                files.append("signals/" + str(path.relative_to(self.bundle.signals_dir)))
        return files

    def read_file(self, rel: str) -> str:
        return self.sandbox.resolve(rel).read_text(encoding="utf-8")

    def grep(self, pattern: str) -> list[str]:
        rx = re.compile(pattern)
        hits: list[str] = []
        for rel in self.list_files():
            if rel.startswith("signals/"):
                continue
            text = self.read_file(rel)
            for idx, line in enumerate(text.splitlines(), start=1):
                if rx.search(line):
                    hits.append(f"{rel}:{idx}:{line}")
        return hits

    def read_log(self, name: str) -> str:
        path = self.bundle.signals_dir / name
        if not path.exists():
            raise AgentVisibleError(f"missing log: {name}")
        return path.read_text(encoding="utf-8")

    def read_metrics(self, name: str) -> str:
        path = self.bundle.signals_dir / name
        if not path.exists():
            raise AgentVisibleError(f"missing metrics: {name}")
        return path.read_text(encoding="utf-8")

    def apply_patch(self, rel: str, content: str) -> None:
        target = self.sandbox.resolve(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
