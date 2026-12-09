"""Project profiles: a named root folder, structure and show code, saved to profiles.json."""

import json
from pathlib import Path

from intake.paths import profiles_path

# ── Model ──────────────────────────────────────────────────────────────────


class ProfileStore:
    """Reads and writes the saved project profiles (profiles.json)."""

    def __init__(self, path: str = None):
        self.path = Path(path) if path else profiles_path()
        self._data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            try:
                with open(self.path) as f:
                    return json.load(f)
            except Exception:
                pass
        return {"profiles": {}, "active": None}

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    # ── CRUD ──

    def names(self) -> list[str]:
        return list(self._data.get("profiles", {}).keys())

    def get(self, name: str) -> dict:
        return self._data["profiles"].get(name, {})

    def active_name(self) -> str:
        return self._data.get("active") or ""

    def active_profile(self) -> dict:
        name = self.active_name()
        return self.get(name) if name else {}

    def add(self, name: str, profile: dict):
        self._data.setdefault("profiles", {})[name] = profile
        self._save()

    def rename(self, old: str, new: str):
        profiles = self._data.get("profiles", {})
        if old in profiles:
            profiles[new] = profiles.pop(old)
            if self._data.get("active") == old:
                self._data["active"] = new
            self._save()

    def remove(self, name: str):
        profiles = self._data.get("profiles", {})
        profiles.pop(name, None)
        if self._data.get("active") == name:
            self._data["active"] = next(iter(profiles), None)
        self._save()

    def set_active(self, name: str):
        self._data["active"] = name
        self._save()

    def update(self, name: str, profile: dict):
        self._data.setdefault("profiles", {})[name] = profile
        self._save()
