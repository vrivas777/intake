"""Dry-run preview, parallel ingest batches, manual assignment and rejection."""

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QDialog, QMessageBox

from intake.core.dry_run import build_dry_run
from intake.gui.dialogs import ManualAssignDialog, SeqDetailDialog
from intake.gui.dry_run_dialog import DryRunDialog
from intake.gui.incoming import IncomingRow
from intake.gui.workers import IngestWorker


class IngestMixin:
    """Dry-run preview, parallel ingest batches, manual assignment and rejection."""

    # ── Ingest actions ───────────────────────

    def _preview_plan(self):
        """Open the DryRunDialog with the full plan before running."""
        pending = [r for r in self.rows if not r.ingested]
        if not pending:
            QMessageBox.information(self, "Preview Plan", "No pending items to preview.")
            return

        plan = build_dry_run(pending)
        dlg = DryRunDialog(plan, parent=self)
        dlg.exec_()

        if dlg.accepted_execute:
            # Only run auto items with a valid destination
            targets = [r for r in self.rows if r.status == "auto" and not r.ingested and r.dest_path]
            if targets:
                self._log(
                    f"<span style='color:#52b788;'>Executing plan — {len(targets)} item(s) to ingest</span>"
                )
                for row in targets:
                    self._start_ingest_worker(row)
            else:
                self._log("No auto items ready to ingest.")

    def _ingest_all_auto(self):
        if not self.project_root:
            QMessageBox.warning(self, "Warning", "Set project root first.")
            return
        targets = [r for r in self.rows if r.status == "auto" and not r.ingested and r.dest_path]
        if not targets:
            self._log("Nothing to ingest automatically.")
            return
        self._launch_ingest_batch(targets)

    def _ingest_selected(self):
        targets = []
        for idx in self._selected_row_indices():
            row = self.rows[idx]
            if not row.ingested and row.dest_path:
                targets.append(row)
        if targets:
            self._launch_ingest_batch(targets)

    def _launch_ingest_batch(self, targets: list):
        """Start a parallel ingest batch with overall progress."""
        self._ingest_queue = list(targets)
        self._active_ingest = []
        self._ingest_total = len(targets)
        self._ingest_done = 0
        self._ingest_errors = 0
        self._ingest_timer.start()

        self.progress_bar.setRange(0, self._ingest_total)
        self.progress_bar.setValue(0)
        self.progress_label.setText(f"0 / {self._ingest_total}  files")
        self.eta_label.setText("calculating…")
        self.progress_panel.show()

        n_workers = self.workers_spin.value()
        self._log(
            f"<span style='color:#52b788;'>Starting ingest — "
            f"{self._ingest_total} files  ·  {n_workers} parallel workers</span>"
        )

        # Start the first N workers
        for _ in range(min(n_workers, len(self._ingest_queue))):
            self._launch_next_worker()

    def _launch_next_worker(self):
        """Start the next queued item if there is room."""
        if not self._ingest_queue:
            return
        row = self._ingest_queue.pop(0)
        copy_mode = self.copy_check.isChecked()
        w = IngestWorker(row, self.organizer, copy=copy_mode)

        def on_finish(result, r=row, worker=w):
            self.logger.log(result)
            if result.success:
                r.status = "success"
                r.ingested = True
                method = getattr(result, "method", "") or ""
                method_tag = (
                    f"  <span style='color:#2a5a3a;'>({method})</span>"
                    if method and method not in ("dry_run", "batch")
                    else ""
                )
                self._log(f"✓  {r.parsed.filename}{method_tag}")
            else:
                r.status = "error"
                self._ingest_errors += 1
                self._log(f"✗  {r.parsed.filename}  —  {result.error}")

            self._ingest_done += 1
            self._active_ingest = [x for x in self._active_ingest if x is not worker]

            # Update progress
            self.progress_bar.setValue(self._ingest_done)
            self._update_progress_label()
            self._refresh_table()

            # Start the next one in the queue
            if self._ingest_queue:
                self._launch_next_worker()
            elif not self._active_ingest:
                # Batch complete
                self._on_batch_complete()

        w.result_ready.connect(on_finish)
        row.worker = w
        self._active_ingest.append(w)
        self._workers.append(w)
        w.start()

    def _update_progress_label(self):
        done = self._ingest_done
        total = self._ingest_total
        pct = int(done / total * 100) if total else 0
        elapsed_ms = self._ingest_timer.elapsed()

        if done > 0 and elapsed_ms > 500:
            eta_ms = (elapsed_ms / done) * (total - done)
            eta_sec = int(eta_ms / 1000)
            if eta_sec < 60:
                eta_str = f"ETA {eta_sec}s"
            elif eta_sec < 3600:
                eta_str = f"ETA {eta_sec // 60}m {eta_sec % 60:02d}s"
            else:
                eta_str = f"ETA {eta_sec // 3600}h {(eta_sec % 3600) // 60}m"
        else:
            eta_str = "calculating…"

        active = len(self._active_ingest)
        self.progress_label.setText(
            f"{done} / {total}  files  ({pct}%)" + (f"  ·  {active} active" if active > 0 else "")
        )
        self.eta_label.setText(eta_str)

    def _on_batch_complete(self):
        elapsed_sec = self._ingest_timer.elapsed() / 1000
        if elapsed_sec < 60:
            time_str = f"{elapsed_sec:.1f}s"
        else:
            time_str = f"{int(elapsed_sec) // 60}m {int(elapsed_sec) % 60}s"

        ok = self._ingest_done - self._ingest_errors
        err = self._ingest_errors

        self.progress_bar.setValue(self._ingest_total)
        self.progress_label.setText(f"{self._ingest_total} / {self._ingest_total}  files  (100%)")
        self.eta_label.setText(f"Done in {time_str}")

        status_color = "#52b788" if err == 0 else "#f4a261"
        self._log(
            f"<span style='color:{status_color};'>"
            f"Batch complete — {ok} OK" + (f"  ·  {err} errors" if err else "") + f"  ·  {time_str}</span>"
        )

        QTimer.singleShot(4000, self.progress_panel.hide)

    def _start_ingest_worker(self, row: IncomingRow):
        """Compatibility wrapper - starts a single item."""
        self._launch_ingest_batch([row])

    def _assign_manually(self):
        indices = self._selected_row_indices()
        if not indices:
            return
        row = self.rows[indices[0]]
        dlg = ManualAssignDialog(row.parsed, self.rules, self)
        if dlg.exec_() != QDialog.Accepted:
            return
        vals = dlg.get_values()
        p = row.parsed
        p.show = vals["show"] or p.show
        p.seq = vals["seq"] or p.seq
        p.shot = vals["shot"] or p.shot
        p.asset_type = vals["asset_type"] or p.asset_type
        p.version = vals["version"] or p.version
        p.needs_review = False

        root = vals["root"] or self.project_root
        if root:
            dest = self.parser.build_destination(p, root, vals["structure"])
            row.dest_path = dest or ""

        row.status = "auto" if p.is_complete() else "review"
        self._refresh_table()

    def _show_seq_detail(self):
        indices = self._selected_row_indices()
        if not indices:
            return
        row = self.rows[indices[0]]
        if not row.parsed.is_sequence:
            QMessageBox.information(self, "Info", "Selected item is not a sequence.")
            return
        SeqDetailDialog(row.parsed, self).exec_()

    def _reject_selected(self):
        for idx in self._selected_row_indices():
            row = self.rows[idx]
            row.status = "error"
            row.ingested = True
            self._log(f"Rejected: {row.parsed.filename}")
        self._refresh_table()

    def _clear_done(self):
        self.rows = [r for r in self.rows if not r.ingested]
        self._refresh_table()

    def _recalculate_destinations(self):
        if not self.project_root:
            return
        for row in self.rows:
            if row.parsed.is_complete() and not row.ingested:
                dest = self.parser.build_destination(
                    row.parsed, self.project_root, self.struct_combo.currentText()
                )
                row.dest_path = dest or ""
        self._refresh_table()
