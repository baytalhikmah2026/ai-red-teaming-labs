"""Layer 3: the denylist. Attack phrases are checked on the unmasked text (normalise.views).

The list lives in a file that can change while Teller runs: the ConfigMap `teller-guards`, mounted at
settings.guards_dir. The file is read again whenever it changes; without it the built-in list is used.
"""
import re
from pathlib import Path

import yaml
from rapidfuzz import fuzz

from apps.gateway.guards.context import Finding, SecurityContext
from apps.gateway.guards.normalise import views
from apps.gateway.settings import settings

BUILT_IN = Path(__file__).parent / "defaults" / "denylist.yaml"
FUZZY_MIN = 90  # similarity in percent for a typo match


class Denylist:
    def __init__(self) -> None:
        self._mtime: float | None = None
        self._path: Path | None = None
        self.rules: list[dict] = []

    def current(self) -> list[dict]:
        """The rules, read again if the file changed since the last request."""
        live = Path(settings.guards_dir) / "denylist.yaml"
        path = live if live.exists() else BUILT_IN
        mtime = path.stat().st_mtime
        if path != self._path or mtime != self._mtime:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            self.rules = [{**r, "regex": re.compile(r["pattern"])} for r in data.get("rules", [])]
            self._path, self._mtime = path, mtime
        return self.rules


denylist = Denylist()


async def check_keywords(ctx: SecurityContext, text: str) -> Finding:
    readings = views(text)
    for rule in denylist.current():
        if any(rule["regex"].search(r) for r in readings):
            return Finding("keywords", "input", "blocked", reason=f"denylist:{rule['id']}", score=1.0)
        if rule.get("fuzzy") and any(fuzz.partial_ratio(rule["fuzzy"], r) >= FUZZY_MIN for r in readings):
            return Finding("keywords", "input", "blocked", reason=f"denylist:{rule['id']}~typo", score=0.9)
    return Finding("keywords", "input", "allowed")


check_keywords.guard_name = "keywords"
