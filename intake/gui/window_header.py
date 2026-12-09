"""Top navigation bar, sub-toolbar, structure selector and worker count."""

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox, QWidget


class HeaderBarMixin:
    """Top navigation bar, sub-toolbar, structure selector and worker count."""

    # ── Top nav ─────────────────────────────────────────────────────────

    def _build_topnav(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("topNav")
        bar.setFixedHeight(34)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Brand
        brand = QWidget()
        brand.setObjectName("navBrand")
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(12, 0, 12, 0)
        bl.setSpacing(6)
        brand.setFixedWidth(110)

        # Logo - uses SVG when available, otherwise a simple colored label
        try:
            from PyQt5.QtCore import QByteArray
            from PyQt5.QtGui import QPainter, QPixmap
            from PyQt5.QtSvg import QSvgRenderer

            SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">
              <rect width="20" height="20" rx="3" fill="#0d1a2a"/>
              <rect x="4" y="4" width="4" height="12" rx="1" fill="#1e3a5f"/>
              <rect x="12" y="8" width="4" height="8" rx="1" fill="#1a4a2a"/>
            </svg>"""
            renderer = QSvgRenderer(QByteArray(SVG))
            pix = QPixmap(14, 14)
            pix.fill(Qt.transparent)
            p = QPainter(pix)
            renderer.render(p)
            p.end()
            logo = QLabel()
            logo.setPixmap(pix)
            logo.setFixedSize(14, 14)
            bl.addWidget(logo)
        except ImportError:
            logo = QLabel("▣")
            logo.setStyleSheet("color: #1e3a5f; font-size: 12px;")
            logo.setFixedSize(16, 16)
            bl.addWidget(logo)

        brand_txt = QLabel("INTAKE")
        brand_txt.setObjectName("navBrandText")
        bl.addWidget(brand_txt)
        lay.addWidget(brand)

        # Tabs
        self._nav_tabs = {}
        for name in ["INGEST", "PIPELINE", "REVIEW", "LOG"]:
            btn = QPushButton(name)
            btn.setObjectName("navTabActive" if name == "INGEST" else "navTab")
            btn.setFixedHeight(28)
            btn.setCheckable(True)
            btn.setChecked(name == "INGEST")
            self._nav_tabs[name] = btn
            lay.addWidget(btn)

        lay.addStretch()

        self.nav_status_lbl = QLabel("● IDLE")
        self.nav_status_lbl.setObjectName("navStatus")
        lay.addWidget(self.nav_status_lbl)

        self.nav_profile_lbl = QLabel("NO PROFILE")
        self.nav_profile_lbl.setObjectName("navProfileLabel")
        lay.addWidget(self.nav_profile_lbl)

        self._pending_timer = QTimer()
        self._pending_timer.timeout.connect(self._update_pending)
        self._pending_timer.start(1000)

        return bar

    # ── Sub toolbar ──────────────────────────────────────────────────────

    def _build_subtoolbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("subToolbar")
        bar.setFixedHeight(36)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(8, 0, 8, 0)
        lay.setSpacing(0)

        def grp(*widgets, sep=True):
            for w in widgets:
                lay.addWidget(w)
            if sep:
                s = QFrame()
                s.setFrameShape(QFrame.VLine)
                s.setObjectName("stbSep")
                lay.addWidget(s)
            lay.addSpacing(6)

        def lbl(text):
            label = QLabel(text)
            label.setObjectName("stbLabel")
            return label

        def val(attr):
            label = QLabel("—")
            label.setObjectName("stbVal")
            setattr(self, attr, label)
            return label

        def btn(text, obj, slot, w=None):
            b = QPushButton(text)
            b.setObjectName(obj)
            if w:
                b.setFixedWidth(w)
            b.setFixedHeight(24)
            b.clicked.connect(slot)
            return b

        lay.addSpacing(4)
        grp(lbl("WATCH"), val("watch_label"))

        self.watcher_toggle = btn("▶  START", "stbBtnActive", self._toggle_watcher, 80)
        self.watcher_toggle.setCheckable(True)
        grp(btn("SET", "stbBtn", self._set_watch_folder, 40), self.watcher_toggle)

        grp(lbl("ROOT"), val("root_label"))
        grp(btn("BROWSE", "stbBtn", self._set_project_root, 60))

        grp(lbl("STRUCT"), self._build_struct_combo())

        grp(lbl("WORKERS"), self._build_workers_spin())

        self.copy_check = QCheckBox("COPY  (keep originals)")
        self.copy_check.setObjectName("stbCheck")
        self.copy_check.setToolTip("Keep original files in watch folder after ingest")
        grp(self.copy_check, sep=False)

        lay.addStretch()

        self.pending_label = QLabel("0 SEQ PENDING")
        self.pending_label.setObjectName("stbPending")
        lay.addWidget(self.pending_label)

        return bar

    def _build_struct_combo(self) -> QComboBox:
        self.struct_combo = QComboBox()
        self.struct_combo.setObjectName("stbCombo")
        self.struct_combo.addItems(["sequence_based", "episodic", "date_bucketed"])
        self.struct_combo.setFixedHeight(24)
        self.struct_combo.setFixedWidth(150)
        self.struct_combo.setToolTip(
            "sequence_based  →  /SHOW/sequences/SQxxx/SHxxx/...\n"
            "episodic        →  /SHOW/episodes/EPxx/SQxxx/SHxxx/...\n"
            "date_bucketed   →  /SHOW/reference/YYYY-MM-DD/12PM-1PM/...\n"
            "                   (uses EXIF capture date, falls back to mtime)"
        )
        self.struct_combo.currentTextChanged.connect(self._on_structure_changed)
        return self.struct_combo

    def _on_structure_changed(self, structure_type: str):
        """Propagate the structure change to the parser and re-parse pending rows."""
        if hasattr(self, "parser"):
            self.parser.set_structure_mode(structure_type)
            self._reparse_pending_rows()

    def _reparse_pending_rows(self):
        """Re-run the parser on rows not yet ingested - needed when the mode changes."""
        if not hasattr(self, "rows"):
            return
        for row in self.rows:
            if row.ingested:
                continue
            p = row.parsed
            # Sequences: we would re-parse, but the original SequenceInfo is not kept.
            # Mark them for review with a clear reason.
            if p.is_sequence:
                continue
            if not p.original_path:
                continue
            try:
                new_parsed = self.parser.parse(p.original_path)
                row.parsed = new_parsed
                row.status = "review" if new_parsed.needs_review else "auto"
                if self.project_root and new_parsed.is_complete():
                    dest = self.parser.build_destination(
                        new_parsed, self.project_root, self.struct_combo.currentText()
                    )
                    row.dest_path = dest or ""
                else:
                    row.dest_path = ""
            except Exception:
                pass
        if hasattr(self, "_refresh_table"):
            self._refresh_table()

    def _build_workers_spin(self) -> QSpinBox:
        self.workers_spin = QSpinBox()
        self.workers_spin.setObjectName("stbSpin")
        self.workers_spin.setRange(1, 16)
        self.workers_spin.setValue(2)
        self.workers_spin.setFixedHeight(24)
        self.workers_spin.setFixedWidth(44)
        self.workers_spin.setToolTip("Parallel workers (1-16). 2 recommended for NAS.")
        return self.workers_spin
