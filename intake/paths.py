"""Where Intake keeps its naming rules, project profiles and logs.

Everything lives in one per-user folder (``~/.intake`` by default, or the folder
named by the ``INTAKE_HOME`` environment variable), never inside the installed
package, so upgrades and read-only installs keep working.
"""

import os
import shutil
from pathlib import Path

PACKAGE_CONFIG = Path(__file__).parent / "config"


def data_dir() -> Path:
    """The per-user data folder, created on first use."""
    root = Path(os.environ.get("INTAKE_HOME") or Path.home() / ".intake")
    root.mkdir(parents=True, exist_ok=True)
    return root


def rules_path() -> Path:
    """The user's editable rules.json, seeded from the packaged default."""
    target = data_dir() / "rules.json"
    if not target.exists():
        shutil.copyfile(PACKAGE_CONFIG / "rules.json", target)
    return target


def profiles_path() -> Path:
    """Saved project profiles."""
    return data_dir() / "profiles.json"


def log_dir() -> Path:
    """Folder for the SQLite ingest log and the daily JSON logs."""
    folder = data_dir() / "logs"
    folder.mkdir(exist_ok=True)
    return folder
