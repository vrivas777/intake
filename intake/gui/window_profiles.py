"""Status filters, watch folder, project root and profile switching."""

from PyQt5.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QWidget

from intake.gui.profile_dialog import ProfileManagerDialog


class ProfilesMixin:
    """Status filters, watch folder, project root and profile switching."""

    # ── Left panel helpers ────────────────────────────────────────────────

    def _set_filter(self, key: str):
        self._active_filter = key
        for k, (row, lbl, _count) in self.filter_btns.items():
            active = k == key
            row.setProperty("active", active)
            row.setStyleSheet(
                "background: #0d1520; border-left: 2px solid #1e3a5f;"
                if active
                else "background: transparent; border-left: 2px solid transparent;"
            )
            lbl.setStyleSheet("color: #7eb8f7;" if active else "color: #333;")
        self._refresh_table()

    def _update_left_counts(self):
        total = len(self.rows)
        auto = sum(1 for r in self.rows if r.status == "auto" and not r.ingested)
        review = sum(1 for r in self.rows if r.status == "review" and not r.ingested)
        done = sum(1 for r in self.rows if r.ingested)
        error = sum(1 for r in self.rows if r.status == "error" and not r.ingested)

        for key, n in [("all", total), ("auto", auto), ("review", review), ("done", done), ("error", error)]:
            _, lbl, count = self.filter_btns[key]
            count.setText(str(n))
            if key == "review" and n > 0:
                count.setStyleSheet(
                    "color: #f4a261; background: #1a1000; padding: 0 4px; border-radius: 2px;"
                )
            else:
                count.setStyleSheet("")

        # Asset type counts
        cam = sum(1 for r in self.rows if (r.parsed.asset_type or "") in ("camera_raw", "camera", "cam"))
        vid = sum(
            1
            for r in self.rows
            if r.parsed.file_category == "video"
            and (r.parsed.asset_type or "") not in ("camera_raw", "camera", "cam")
        )
        seq = sum(1 for r in self.rows if r.parsed.is_sequence)
        aud = sum(1 for r in self.rows if r.parsed.file_category == "audio")
        oth = total - cam - vid - seq - aud
        for key, n in [
            ("CAMERA_RAW", cam),
            ("VIDEO", vid),
            ("IMAGE_SEQ", seq),
            ("AUDIO", aud),
            ("OTHER", max(oth, 0)),
        ]:
            if key in self.asset_type_counts:
                self.asset_type_counts[key].setText(str(n))

    def _refresh_profile_sidebar(self):
        while self._profile_list_layout.count():
            item = self._profile_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        active = self.profile_store.active_name()
        for name in self.profile_store.names():
            row = QWidget()
            row.setObjectName("filterRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 0, 10, 0)
            row.setFixedHeight(26)
            is_active = name == active
            dot = QLabel("●" if is_active else "○")
            dot.setStyleSheet(
                f"color: {'#52b788' if is_active else '#1e3a5f'}; font-size: 7px; min-width: 10px;"
            )
            rl.addWidget(dot)
            lbl = QLabel(name[:20])
            lbl.setObjectName("filterLabel")
            lbl.setStyleSheet(f"color: {'#7eb8f7' if is_active else '#333'};")
            rl.addWidget(lbl, 1)
            row.mousePressEvent = lambda e, n=name: self._activate_profile_by_name(n)
            self._profile_list_layout.addWidget(row)

    def _activate_profile_by_name(self, name: str):
        self.profile_store.set_active(name)
        self._load_profile(name)
        self._refresh_profile_sidebar()
        if hasattr(self, "profile_combo"):
            self._refresh_profile_combo()

    # ── Watcher & Detector ───────────────────

    def _set_watch_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select watch folder")
        if folder:
            self.watch_folder = folder
            display = folder if len(folder) <= 55 else "…" + folder[-52:]
            self.watch_label.setText(display)
            self.watch_label.setToolTip(folder)
            self._save_settings()
            self._log(f"Watch folder: {folder}")

    def _set_project_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select project root")
        if folder:
            self._apply_root(folder)
            self._save_settings()

    def _apply_root(self, folder: str):
        self.project_root = folder
        display = folder if len(folder) <= 55 else "…" + folder[-52:]
        self.root_label.setText(display)
        self.root_label.setToolTip(folder)
        self._log(f"Root: {folder}")
        self._recalculate_destinations()

    def _open_profile_manager(self):
        dlg = ProfileManagerDialog(self.profile_store, parent=self)
        dlg.profile_selected.connect(self._on_profile_activated)
        dlg.exec_()
        # Refresh combo after any saves/deletes
        self._refresh_profile_combo()

    def _refresh_profile_combo(self):
        # Sidebar-based — no combo needed
        self._refresh_profile_sidebar()
        active = self.profile_store.active_name()
        if active:
            self._load_profile(active)

    def _on_profile_combo_changed(self, index: int):
        name = self.profile_combo.itemData(index)
        if name:
            self.profile_store.set_active(name)
            self._load_profile(name)

    def _on_profile_activated(self, name: str, profile: dict):
        self._refresh_profile_combo()

    def _load_profile(self, name: str):
        profile = self.profile_store.get(name)
        if not profile:
            return
        root = profile.get("root", "")
        struct = profile.get("structure", "sequence_based")
        show = profile.get("show", "")

        if root:
            self._apply_root(root)
        idx = self.struct_combo.findText(struct)
        if idx >= 0:
            self.struct_combo.setCurrentIndex(idx)

        # Pass the show to the parser so ARRI and other patterns can use it
        if show:
            self.parser.set_active_show(show)

        # Propagate the structure mode to the parser (needed for date_bucketed)
        self.parser.set_structure_mode(struct)

        self._log(
            f"<span style='color:#1a4a2a;'>Profile loaded:</span>"
            f"  <span style='color:#2a5282;'>{name}</span>" + (f"  · {show}" if show else "")
        )
        # Update nav label
        nav_txt = f"{name}  ·  {show}" if show else name
        if hasattr(self, "nav_profile_lbl"):
            self.nav_profile_lbl.setText(nav_txt[:30])
        if hasattr(self, "profile_combo"):
            self._refresh_profile_combo()
        self._refresh_profile_sidebar()
        # Re-parse items in review that can benefit from the active show
        self._reparse_review_items()

    def _reparse_review_items(self):
        """Retry parsing review items after a profile change."""
        reparsed = 0
        for row in self.rows:
            if row.ingested or row.status != "review":
                continue
            p = row.parsed
            # Only re-parse if the reason was a missing show (ARRI pattern)
            if "profile" in p.review_reason.lower() or not p.show:
                new_parsed = self.parser.parse(p.original_path)
                if new_parsed.show and not new_parsed.needs_review:
                    row.parsed = new_parsed
                    row.status = "auto"
                    if self.project_root:
                        dest = self.parser.build_destination(
                            new_parsed, self.project_root, self.struct_combo.currentText()
                        )
                        row.dest_path = dest or ""
                    reparsed += 1
        if reparsed:
            self._log(f"<span style='color:#52b788;'>Re-parsed {reparsed} item(s) → now Auto</span>")
            self._refresh_table()
