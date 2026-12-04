"""The sensitivity dial: one setting that tunes several layers at once (Lab 29).

The file sensitivity.yaml names the active level and what each level means. Like the denylist, it
lives in the ConfigMap teller-guards and is read again whenever it changes, so the dial can be
turned without a restart. Without the file, the built-in copy is used.
"""
from pathlib import Path

import yaml

from apps.gateway.settings import settings

BUILT_IN = Path(__file__).parent / "defaults" / "sensitivity.yaml"


class Dial:
    def __init__(self) -> None:
        self._key: tuple | None = None
        self._values: dict = {}

    def values(self) -> dict:
        """The settings of the active level, for example {"similarity_block": 0.85, ...}."""
        live = Path(settings.guards_dir) / "sensitivity.yaml"
        path = live if live.exists() else BUILT_IN
        key = (path, path.stat().st_mtime)
        if key != self._key:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            self._values = {"level": data["level"], **data["levels"][data["level"]]}
            self._key = key
        return self._values


dial = Dial()
