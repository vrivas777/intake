"""Headless end-to-end: scan a watch folder, then ingest everything into the project."""

import time

import pytest
from PyQt5.QtWidgets import QMessageBox

from intake.gui.main_window import IntakeWindow

from .conftest import touch


def wait_until(app, condition, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        app.processEvents()
        if condition():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture()
def window(qapp, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    win = IntakeWindow()
    win.show()
    yield win
    win.close()


def test_scan_and_ingest(window, qapp, tmp_path):
    incoming, project = tmp_path / "incoming", tmp_path / "project"
    for frame in (1003, 1001, 1002):
        touch(incoming / f"ABC_SQ010_SH020_plate_v001.{frame}.exr")
    touch(incoming / "ABC_SQ020_SH030_plate_v002.exr")
    touch(incoming / "mystery_file.mov")

    window.watch_folder = str(incoming)
    window._apply_root(str(project))
    window._scan_existing()
    assert wait_until(qapp, lambda: len(window.rows) == 3)

    statuses = sorted(row.status for row in window.rows)
    assert statuses == ["auto", "auto", "review"]

    window._ingest_all_auto()
    assert wait_until(qapp, lambda: sum(row.ingested for row in window.rows) == 2)

    seq_dir = project / "ABC/sequences/SQ010/SH020/plates/main/v001"
    assert sorted(p.name for p in seq_dir.iterdir()) == [
        f"ABC_SQ010_SH020_plate_v001.{f}.exr" for f in (1001, 1002, 1003)
    ]
    assert (project / "ABC/sequences/SQ020/SH030/plates/main/v002/ABC_SQ020_SH030_plate_v002.exr").exists()
    # The unknown file stays in the watch folder for a human to assign.
    assert (incoming / "mystery_file.mov").exists()
