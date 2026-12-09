"""Intake main window, assembled from focused mixins."""

import json

from PyQt5.QtCore import QElapsedTimer, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from intake.core.metadata_logger import MetadataLogger
from intake.core.organizer import Organizer
from intake.core.parser import FileParser
from intake.core.sequence_detector import SequenceDetector
from intake.gui.incoming import IncomingRow
from intake.gui.window_header import HeaderBarMixin
from intake.gui.window_ingest import IngestMixin
from intake.gui.window_panels import PanelsMixin
from intake.gui.window_profiles import ProfilesMixin
from intake.gui.window_session import SessionMixin
from intake.gui.window_theme import ThemeMixin
from intake.gui.window_watch import WatchMixin
from intake.paths import rules_path
from intake.profiles import ProfileStore

#  Main window


class IntakeWindow(
    HeaderBarMixin, PanelsMixin, ProfilesMixin, WatchMixin, IngestMixin, SessionMixin, ThemeMixin, QMainWindow
):
    _new_file_signal = pyqtSignal(str)
    _new_seq_signal = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        with open(rules_path(), encoding="utf-8") as f:
            self.rules = json.load(f)

        self.parser = FileParser()
        self.organizer = Organizer()
        self.logger = MetadataLogger()
        self.watcher = None
        self.seq_detector: SequenceDetector = None

        self.rows: list[IncomingRow] = []
        self.watch_folder = ""
        self.project_root = ""
        self._workers = []
        self._active_filter = "all"

        # Parallel ingest state
        self._ingest_queue: list = []
        self._active_ingest: list = []
        self._ingest_total = 0
        self._ingest_done = 0
        self._ingest_errors = 0
        self._ingest_timer = QElapsedTimer()

        self.profile_store = ProfileStore()

        self._new_file_signal.connect(self._on_new_file_detected)
        self._new_seq_signal.connect(self._on_sequence_ready)

        self._init_ui()
        self._apply_scratch_theme()
        self._load_settings()
        self._refresh_profile_combo()
        self._refresh_profile_sidebar()
        self._set_filter("all")
        self._log_welcome()

    # ── UI ──────────────────────────────────────────────────────────────

    def _init_ui(self):
        self.setWindowTitle("Intake  ·  Media ingest")
        self.setMinimumSize(1100, 680)
        self.resize(1480, 860)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_topnav())
        root.addWidget(self._build_subtoolbar())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        body.addWidget(self._build_left_panel())
        body.addWidget(self._build_center_panel(), 1)
        body.addWidget(self._build_right_panel())

        body_w = QWidget()
        body_w.setLayout(body)
        root.addWidget(body_w, 1)

        root.addWidget(self._build_actionbar())
        root.addWidget(self._build_statusbar())

        self._build_menu()
        self._apply_scratch_theme()
