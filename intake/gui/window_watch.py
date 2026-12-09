"""Watching the incoming folder, scanning existing files and filling the table."""

from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QMessageBox, QTableWidgetItem

from intake.core.parser import ParsedFile
from intake.core.sequence_detector import SequenceDetector, SequenceInfo
from intake.core.watcher import FolderWatcher
from intake.gui.incoming import IncomingRow
from intake.gui.status import STATUS_COLORS, STATUS_TEXT
from intake.gui.workers import ParseWorker, SeqParseWorker


class WatchMixin:
    """Watching the incoming folder, scanning existing files and filling the table."""

    def _toggle_watcher(self, checked: bool):
        if checked:
            if not self.watch_folder:
                QMessageBox.warning(self, "Warning", "Set a watch folder first.")
                self.watcher_toggle.setChecked(False)
                return

            # Create the SequenceDetector
            self.seq_detector = SequenceDetector(
                on_sequence_ready=lambda s: self._new_seq_signal.emit(s),
                on_single_file=lambda p: self._new_file_signal.emit(p),
                settle_time=4.0,
            )

            # Create the watcher that feeds the detector
            self.watcher = FolderWatcher(
                self.watch_folder, on_file_detected=lambda p: self.seq_detector.add_file(p)
            )
            self.watcher.start()

            self.watcher_toggle.setText("■  STOP")
            self.watcher_toggle.setChecked(True)
            if hasattr(self, "nav_status_lbl"):
                self.nav_status_lbl.setText("● WATCHING")
                self.nav_status_lbl.setStyleSheet(
                    "color: #52b788; font-size: 8pt; letter-spacing: 1px; padding: 0 12px;"
                )
            if hasattr(self, "sb_watch"):
                self.sb_watch.setText(f"WATCHING  {self.watch_folder[:50]}")
                self.sb_watch.setStyleSheet(
                    "color: #1a4a2a; font-size: 7pt; letter-spacing: 1px; padding: 0 8px;"
                )
            self._log(f"Watcher started → {self.watch_folder}  (seq settle: 4s)")
        else:
            if self.seq_detector:
                self.seq_detector.flush_all()
            if self.watcher:
                self.watcher.stop()
                self.watcher = None
            self.watcher_toggle.setText("▶  START")
            self.watcher_toggle.setChecked(False)
            if hasattr(self, "nav_status_lbl"):
                self.nav_status_lbl.setText("● IDLE")
                self.nav_status_lbl.setStyleSheet(
                    "color: #1a3a2a; font-size: 8pt; letter-spacing: 1px; padding: 0 12px;"
                )
            if hasattr(self, "sb_watch"):
                self.sb_watch.setText("IDLE")
                self.sb_watch.setStyleSheet("")
            self._log("Watcher stopped.")

    def _scan_existing(self):
        if not self.watch_folder:
            QMessageBox.warning(self, "Warning", "Set a watch folder first.")
            return

        detector = SequenceDetector(
            on_sequence_ready=lambda s: self._new_seq_signal.emit(s),
            on_single_file=lambda p: self._new_file_signal.emit(p),
            settle_time=0.5,  # faster for the initial scan
        )

        tmp = FolderWatcher(self.watch_folder, on_file_detected=lambda p: None)
        files = tmp.scan_existing()

        if not files:
            self._log("No files found in folder.")
            return

        self._log(f"Scanning {len(files)} existing file(s)…")
        for f in files:
            detector.add_file(f)

        # Give it time to settle, then flush
        QTimer.singleShot(1500, detector.flush_all)
        self._log("Scan complete. Sequences will appear in ~1.5s.")

    def _flush_pending(self):
        if self.seq_detector:
            count = self.seq_detector.pending_count()
            self.seq_detector.flush_all()
            self._log(f"Flushed {count} pending sequence(s).")
        else:
            self._log("No active detector.")

    def _update_pending(self):
        if self.seq_detector:
            n = self.seq_detector.pending_count()
            self.pending_label.setText(f"Sequences: {n} pending")
            self.pending_label.setStyleSheet(f"color: {'#f4a261' if n > 0 else '#888'}; font-size: 9pt;")

    # ── File / Sequence received ─────────────

    def _on_new_file_detected(self, filepath: str):
        """Single file (no frame number, or a non-image extension)."""
        self._log(f"File detected: {Path(filepath).name}")
        w = ParseWorker(filepath, self.parser)
        w.file_ready.connect(self._on_parsed)
        self._workers.append(w)
        w.start()

    def _on_sequence_ready(self, seq_info: SequenceInfo):
        """Complete sequence detected - one ParsedFile for all frames."""
        self._log(
            f"Sequence ready: <span style='color:#7eb8f7'>{seq_info.display_name}</span>"
            f"  <span style='color:#888'>({seq_info.frame_count} frames, "
            f"range {seq_info.frame_range})</span>"
        )
        if seq_info.missing_frames:
            self._log(
                f"  <span style='color:#e07070'>⚠ {len(seq_info.missing_frames)} missing frame(s): "
                f"{seq_info.missing_frames[:5]}"
                f"{'…' if len(seq_info.missing_frames) > 5 else ''}</span>"
            )
        w = SeqParseWorker(seq_info, self.parser)
        w.seq_ready.connect(self._on_parsed)
        self._workers.append(w)
        w.start()

    def _on_parsed(self, parsed: ParsedFile):
        row = IncomingRow(parsed)
        if self.project_root and parsed.is_complete():
            dest = self.parser.build_destination(parsed, self.project_root, self.struct_combo.currentText())
            row.dest_path = dest or ""
        self.rows.append(row)
        self._add_table_row(row)
        self._update_count()

    # ── Table ────────────────────────────────

    def _add_table_row(self, row: IncomingRow):
        p = row.parsed
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setRowHeight(r, 28)

        # Column 1: type
        if p.is_sequence:
            type_text = f"SEQ {p.frame_count}f"
        else:
            cat = (p.file_category or "file").upper()
            type_text = cat[:8]

        status_text = "⚠ Review" if row.status == "review" else "✓ Auto"

        # Warn about missing frames in the status
        if p.is_sequence and p.missing_frames:
            status_text = f"⚠ {len(p.missing_frames)} miss"
            row.status = "review"

        dest_display = row.dest_path or ("? set project root" if not self.project_root else "? review needed")

        vals = [
            status_text,
            type_text,
            p.filename,
            p.show or "—",
            p.seq or "—",
            p.shot or "—",
            (p.asset_type or "—").upper(),
            f"v{p.version}" if p.version else "—",
            dest_display,
        ]

        bg = QColor(STATUS_COLORS.get(row.status, "#3a3a3a"))
        text = QColor(STATUS_TEXT.get(row.status, "#cccccc"))

        for col, val in enumerate(vals):
            item = QTableWidgetItem(str(val))
            item.setBackground(bg)
            item.setForeground(text)
            item.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            self.table.setItem(r, col, item)

        # Store the row index in column 0
        self.table.item(r, 0).setData(Qt.UserRole, len(self.rows) - 1)

    def _refresh_table(self):
        self.table.setRowCount(0)
        for row in self.rows:
            if self._active_filter == "all":
                self._add_table_row(row)
            elif self._active_filter == "auto" and row.status == "auto" and not row.ingested:
                self._add_table_row(row)
            elif self._active_filter == "review" and row.status == "review" and not row.ingested:
                self._add_table_row(row)
            elif self._active_filter == "done" and row.ingested:
                self._add_table_row(row)
            elif self._active_filter == "error" and row.status == "error" and not row.ingested:
                self._add_table_row(row)
        self._update_count()

    def _update_count(self):
        total = len(self.rows)
        review = sum(1 for r in self.rows if r.status == "review" and not r.ingested)
        seqs = sum(1 for r in self.rows if r.parsed.is_sequence)
        done = sum(1 for r in self.rows if r.ingested)
        self.count_label.setText(f"{total} ITEMS  ·  {seqs} SEQ  ·  {review} REVIEW  ·  {done} DONE")
        self._update_left_counts()

    def _selected_row_indices(self) -> list[int]:
        seen = set()
        result = []
        for item in self.table.selectedItems():
            idx = self.table.item(item.row(), 0).data(Qt.UserRole)
            if idx not in seen:
                seen.add(idx)
                result.append(idx)
        return result
