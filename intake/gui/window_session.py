"""Context menu, activity log, rules file, saved settings and shutdown."""

import os
from datetime import datetime

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtWidgets import QMenu

from intake.gui.dialogs import SeqDetailDialog
from intake.paths import rules_path


class SessionMixin:
    """Context menu, activity log, rules file, saved settings and shutdown."""

    # ── Context menu / double click ──────────

    def _context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return
        menu = QMenu()
        menu.addAction("Ingest selected", self._ingest_selected)
        menu.addAction("Assign manually…", self._assign_manually)
        menu.addAction("Sequence detail…", self._show_seq_detail)
        menu.addSeparator()
        menu.addAction("Reject", self._reject_selected)
        menu.exec_(self.table.viewport().mapToGlobal(pos))

    def _on_double_click(self, index):
        row_idx = self.table.item(index.row(), 0).data(Qt.UserRole)
        row = self.rows[row_idx]
        if row.parsed.is_sequence and index.column() in (1, 2):
            SeqDetailDialog(row.parsed, self).exec_()
        elif row.status == "review":
            self._assign_manually()
        elif row.status == "auto" and not row.ingested and row.dest_path:
            self._start_ingest_worker(row)
            self._refresh_table()

    # ── Log ─────────────────────────────────

    def _log_welcome(self):
        self.log_text.append(
            "<span style='color:#2a5a2a; font-size:8pt; letter-spacing:1px;'>"
            "─────────────────────────────────────────</span>"
        )
        self.log_text.append(
            "<span style='color:#2d6a4f; font-weight:bold;'>"
            "  INTAKE  </span>"
            "<span style='color:#333;'>ready</span>"
        )
        self.log_text.append(
            "<span style='color:#2a5a2a; font-size:8pt; letter-spacing:1px;'>"
            "─────────────────────────────────────────</span>"
        )
        self.log_text.append("")
        self.log_text.append(
            "<span style='color:#333;'>  1.  Set Watch Folder  →  folder you drop incoming files into</span>"
        )
        self.log_text.append(
            "<span style='color:#333;'>  2.  Set Project Root  →  P:/ or //NAS/projects/</span>"
        )
        self.log_text.append(
            "<span style='color:#333;'>  3.  Start Watching    →  auto-detect &amp; organize</span>"
        )
        self.log_text.append("")

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(
            f"<span style='color:#1e3a5f; font-size:7pt;'>{ts}</span>"
            f"&nbsp;&nbsp;<span style='color:#2a4a2a;'>{msg}</span>"
        )

    def _open_rules(self):
        import platform
        import subprocess

        path = str(rules_path())
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])

    # ── Settings ────────────────────────────

    def _save_settings(self):
        s = QSettings("Intake", "Intake")
        s.setValue("watch_folder", self.watch_folder)
        s.setValue("project_root", self.project_root)

    def _load_settings(self):
        s = QSettings("Intake", "Intake")
        wf = s.value("watch_folder", "")
        pr = s.value("project_root", "")
        if wf:
            self.watch_folder = wf
            self.watch_label.setText(wf)
            self.watch_label.setStyleSheet("color: #52b788;")
        if pr:
            self.project_root = pr
            # root_label is updated in _refresh_profile_combo

    def closeEvent(self, event):
        if self.seq_detector:
            self.seq_detector.flush_all()
        if self.watcher:
            self.watcher.stop()
        self._save_settings()
        event.accept()
