"""Shared fixtures: an isolated data folder and a headless Qt application."""

import os
import sys
import tempfile

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Rules, profiles and logs go to a throwaway folder, never the real ~/.intake.
os.environ["INTAKE_HOME"] = tempfile.mkdtemp(prefix="intake-tests-")
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp(prefix="intake-settings-"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def qapp():
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["intake-tests"])
    yield app


def touch(path, data=b"x" * 64):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path
