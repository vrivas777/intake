"""Left sidebar, incoming table, log panel, action bar, status bar and menu."""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class PanelsMixin:
    """Left sidebar, incoming table, log panel, action bar, status bar and menu."""

    # ── Left panel ───────────────────────────────────────────────────────

    def _build_left_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("leftPanel")
        panel.setFixedWidth(188)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        def section_header(text, color="#1e3a5f"):
            h = QWidget()
            h.setObjectName("sectionHeader")
            hl = QHBoxLayout(h)
            hl.setContentsMargins(10, 0, 10, 0)
            h.setFixedHeight(26)
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; font-size: 9px;")
            hl.addWidget(dot)
            lbl = QLabel(text)
            lbl.setObjectName("sectionHeaderText")
            hl.addWidget(lbl)
            hl.addStretch()
            return h

        # Status filter
        lay.addWidget(section_header("FILTER"))
        self.filter_btns = {}
        for label, key, color in [
            ("ALL FILES", "all", "#1e3a5f"),
            ("AUTO", "auto", "#1a4a2a"),
            ("REVIEW", "review", "#4a3a10"),
            ("DONE", "done", "#1e3050"),
            ("ERROR", "error", "#3a1a1a"),
        ]:
            row = QWidget()
            row.setObjectName("filterRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 0, 10, 0)
            row.setFixedHeight(28)
            dot = QLabel("■")
            dot.setStyleSheet(f"color: {color}; font-size: 7px; min-width: 10px;")
            rl.addWidget(dot)
            lbl = QLabel(label)
            lbl.setObjectName("filterLabel")
            rl.addWidget(lbl, 1)
            count = QLabel("0")
            count.setObjectName("filterCount")
            rl.addWidget(count)
            row.setProperty("filterKey", key)
            row.mousePressEvent = lambda e, k=key: self._set_filter(k)
            lay.addWidget(row)
            self.filter_btns[key] = (row, lbl, count)

        # Asset type section
        lay.addWidget(section_header("ASSET TYPE", "#1a4a2a"))
        self.asset_type_counts = {}
        for atype in ["CAMERA_RAW", "VIDEO", "IMAGE_SEQ", "AUDIO", "OTHER"]:
            row = QWidget()
            row.setObjectName("filterRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 0, 10, 0)
            row.setFixedHeight(26)
            lbl = QLabel(atype)
            lbl.setObjectName("filterLabel")
            lbl.setStyleSheet("color: #2a4a6a;")
            rl.addWidget(lbl, 1)
            count = QLabel("0")
            count.setObjectName("filterCount")
            rl.addWidget(count)
            lay.addWidget(row)
            self.asset_type_counts[atype] = count

        # Profiles section
        lay.addWidget(section_header("PROFILES", "#2a4060"))
        self.profile_list_widget = QWidget()
        self.profile_list_widget.setObjectName("profileListWidget")
        self._profile_list_layout = QVBoxLayout(self.profile_list_widget)
        self._profile_list_layout.setContentsMargins(0, 0, 0, 0)
        self._profile_list_layout.setSpacing(0)
        lay.addWidget(self.profile_list_widget)

        add_prof = QWidget()
        add_prof.setObjectName("filterRow")
        add_pl = QHBoxLayout(add_prof)
        add_pl.setContentsMargins(10, 0, 10, 0)
        add_prof.setFixedHeight(22)
        add_lbl = QLabel("+ MANAGE PROFILES")
        add_lbl.setObjectName("filterLabel")
        add_lbl.setStyleSheet("color: #1e3a5f;")
        add_pl.addWidget(add_lbl)
        add_prof.mousePressEvent = lambda e: self._open_profile_manager()
        lay.addWidget(add_prof)

        lay.addStretch()
        return panel

    # ── Center panel ─────────────────────────────────────────────────────

    def _build_center_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("centerPanel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Table header bar
        self.table_header_bar = QWidget()
        self.table_header_bar.setObjectName("tableHeaderBar")
        self.table_header_bar.setFixedHeight(28)
        thb = QHBoxLayout(self.table_header_bar)
        thb.setContentsMargins(10, 0, 10, 0)
        thb.setSpacing(8)
        thb_lbl = QLabel("INCOMING FILES")
        thb_lbl.setObjectName("tableHeaderTitle")
        thb.addWidget(thb_lbl)
        self.count_label = QLabel("0 ITEMS")
        self.count_label.setObjectName("tableHeaderCount")
        thb.addWidget(self.count_label)
        thb.addStretch()
        lay.addWidget(self.table_header_bar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(
            ["STATUS", "TYPE", "NAME / PATTERN", "SHOW", "SEQ", "SHOT", "ASSET", "VER", "DESTINATION"]
        )
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(8, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 80)
        self.table.setColumnWidth(1, 68)
        self.table.setColumnWidth(3, 52)
        self.table.setColumnWidth(4, 60)
        self.table.setColumnWidth(5, 60)
        self.table.setColumnWidth(6, 76)
        self.table.setColumnWidth(7, 44)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.doubleClicked.connect(self._on_double_click)
        lay.addWidget(self.table)

        # Progress panel
        self.progress_panel = QWidget()
        self.progress_panel.setObjectName("progressPanel")
        self.progress_panel.setFixedHeight(22)
        self.progress_panel.hide()
        pp = QHBoxLayout(self.progress_panel)
        pp.setContentsMargins(10, 0, 10, 0)
        pp.setSpacing(10)

        self.progress_label = QLabel("0 / 0  FILES")
        self.progress_label.setObjectName("progressLabel")
        pp.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setObjectName("globalProgress")
        pp.addWidget(self.progress_bar, 1)

        self.eta_label = QLabel("")
        self.eta_label.setObjectName("etaLabel")
        pp.addWidget(self.eta_label)

        lay.addWidget(self.progress_panel)

        return panel

    # ── Right panel (log) ─────────────────────────────────────────────────

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("rightPanel")
        panel.setFixedWidth(220)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        hdr = QWidget()
        hdr.setObjectName("sectionHeader")
        hdr.setFixedHeight(22)
        hdrl = QHBoxLayout(hdr)
        hdrl.setContentsMargins(10, 0, 10, 0)
        dot = QLabel("●")
        dot.setStyleSheet("color: #1a4a2a; font-size: 7px;")
        hdrl.addWidget(dot)
        htxt = QLabel("ACTIVITY")
        htxt.setObjectName("sectionHeaderText")
        hdrl.addWidget(htxt)
        hdrl.addStretch()
        btn_clear = QPushButton("CLR")
        btn_clear.setObjectName("logClearBtn")
        btn_clear.setFixedSize(28, 16)
        hdrl.addWidget(btn_clear)
        lay.addWidget(hdr)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setObjectName("logView")
        lay.addWidget(self.log_text)

        btn_clear.clicked.connect(self.log_text.clear)
        return panel

    # ── Action bar ───────────────────────────────────────────────────────

    def _build_actionbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("actionBar")
        bar.setFixedHeight(36)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(8, 0, 8, 0)
        lay.setSpacing(3)

        def _mk(label, slot, obj="abBtn"):
            b = QPushButton(label)
            b.setObjectName(obj)
            b.setFixedHeight(24)
            b.clicked.connect(slot)
            return b

        def sep():
            s = QFrame()
            s.setFrameShape(QFrame.VLine)
            s.setObjectName("abSep")
            lay.addWidget(s)

        self.btn_preview = _mk("◉ PREVIEW PLAN", self._preview_plan, "abBtnPrimary")
        self.btn_ingest_all = _mk("✓ INGEST ALL AUTO", self._ingest_all_auto, "abBtnPrimary")
        self.btn_ingest_sel = _mk("→ INGEST SELECTED", self._ingest_selected, "abBtnPrimary")
        sep()
        self.btn_assign = _mk("✎ ASSIGN", self._assign_manually)
        self.btn_detail = _mk("☰ SEQ DETAIL", self._show_seq_detail)
        sep()
        self.btn_reject = _mk("✗ REJECT", self._reject_selected, "abBtnDanger")
        lay.addStretch()
        self.btn_flush = _mk("⚡ FLUSH SEQS", self._flush_pending)
        self.btn_clear = _mk("CLEAR DONE", self._clear_done)

        for b in [
            self.btn_preview,
            self.btn_ingest_all,
            self.btn_ingest_sel,
            self.btn_assign,
            self.btn_detail,
            self.btn_reject,
            self.btn_flush,
            self.btn_clear,
        ]:
            lay.addWidget(b)

        return bar

    # ── Status bar ───────────────────────────────────────────────────────

    def _build_statusbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("bottomStatus")
        bar.setFixedHeight(22)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(10, 0, 10, 0)
        lay.setSpacing(0)

        self.sb_watch = QLabel("IDLE")
        self.sb_struct = QLabel("SEQUENCE_BASED")
        self.sb_copy = QLabel("COPY  OFF")
        self.sb_workers = QLabel("WORKERS  2")

        for lbl in [self.sb_watch, self.sb_struct, self.sb_copy, self.sb_workers]:
            lbl.setObjectName("sbItem")
            lay.addWidget(lbl)
            sep = QFrame()
            sep.setFrameShape(QFrame.VLine)
            sep.setObjectName("sbSep")
            lay.addWidget(sep)

        lay.addStretch()
        return bar

    def _build_menu(self):
        mb = self.menuBar()
        mb.setObjectName("scratchMenuBar")
        fm = mb.addMenu("File")
        fm.addAction("Set Watch Folder…", self._set_watch_folder)
        fm.addAction("Set Project Root…", self._set_project_root)
        fm.addSeparator()
        fm.addAction("Scan existing files", self._scan_existing)
        fm.addAction("Flush pending sequences", self._flush_pending)
        fm.addSeparator()
        fm.addAction("Exit", self.close)
        rm = mb.addMenu("Rules")
        rm.addAction("Open rules.json", self._open_rules)
        pm = mb.addMenu("Profiles")
        pm.addAction("Manage profiles…", self._open_profile_manager)
