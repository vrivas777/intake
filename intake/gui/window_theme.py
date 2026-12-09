"""The window's dark theme stylesheet."""


class ThemeMixin:
    """The window's dark theme stylesheet."""

    # ── Dark theme ───────────────────────────

    def _apply_scratch_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e1e;
                color: #c8c8c8;
                font-family: 'Consolas', 'Cascadia Code', 'Courier New', monospace;
                font-size: 11pt;
            }
            QMenuBar {
                background-color: #252526;
                color: #9d9d9d;
                border-bottom: 1px solid #1a1a1a;
                font-size: 11pt;
                letter-spacing: 1px;
            }
            QMenuBar::item:selected { background-color: #2d2d30; color: #d4d4d4; }
            QMenu {
                background-color: #252526;
                color: #c8c8c8;
                border: 1px solid #3a3a3a;
                font-size: 10pt;
            }
            QMenu::item:selected { background-color: #094771; color: #fff; }
            QMenu::separator { background-color: #3a3a3a; height: 1px; }
            #topNav { background-color: #252526; border-bottom: 1px solid #1a1a1a; }
            #navBrand { border-right: 1px solid #3a3a3a; }
            #navBrandText { color: #c8a84b; font-size: 10pt; letter-spacing: 4px; font-weight: bold; }
            #navTab {
                background: transparent; color: #6a6a6a;
                border: none; border-right: 1px solid #2d2d2d; border-radius: 0;
                padding: 0 14px; font-size: 10pt; letter-spacing: 1px;
            }
            #navTab:hover { color: #c8c8c8; background: #2d2d30; }
            #navTabActive {
                background: #1e1e1e; color: #c8a84b;
                border: none; border-right: 1px solid #2d2d2d;
                border-bottom: 2px solid #c8a84b; border-radius: 0;
                padding: 0 14px; font-size: 10pt; letter-spacing: 1px;
            }
            #navStatus { color: #4ec994; font-size: 10pt; letter-spacing: 1px; padding: 0 12px; }
            #navProfileLabel {
                color: #c8a84b; font-size: 10pt; letter-spacing: 1px;
                padding: 0 14px; border-left: 1px solid #3a3a3a;
            }
            #subToolbar { background-color: #2d2d30; border-bottom: 1px solid #1a1a1a; }
            #stbLabel { color: #c8a84b; font-size: 9pt; letter-spacing: 1px; padding: 0 6px; }
            #stbVal { color: #4ec994; font-size: 10pt; padding: 0 4px; max-width: 180px; }
            #stbSep { color: #3a3a3a; max-width: 1px; margin: 4px 4px; }
            #stbBtn {
                background: #3c3c3c; color: #9d9d9d; border: 1px solid #555;
                border-radius: 0; padding: 0 6px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #stbBtn:hover { border-color: #c8a84b; color: #d4d4d4; }
            #stbBtnActive {
                background: #094771; color: #4ec994; border: 1px solid #0e6198;
                border-radius: 0; padding: 0 6px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #stbBtnActive:checked { background: #4a1a1a; color: #f48771; border-color: #6a2a2a; }
            #stbCombo {
                background: #3c3c3c; color: #9d9d9d; border: 1px solid #555;
                border-radius: 0; padding: 0 4px; font-size: 9pt; letter-spacing: 1px;
            }
            #stbCombo::drop-down { border: none; width: 14px; }
            QComboBox QAbstractItemView {
                background: #252526; color: #c8c8c8;
                selection-background-color: #094771; border: 1px solid #3a3a3a;
            }
            #stbSpin {
                background: #3c3c3c; color: #c8a84b; border: 1px solid #555;
                border-radius: 0; padding: 0 2px; font-size: 10pt; font-weight: bold;
            }
            #stbSpin::up-button, #stbSpin::down-button { width: 12px; background: #4a4a4a; border: none; }
            #stbCheck { color: #9d9d9d; font-size: 9pt; letter-spacing: 1px; }
            #stbCheck::indicator { width: 12px; height: 12px; border: 1px solid #555; border-radius: 0; background: #3c3c3c; }
            #stbCheck::indicator:checked { background: #094771; border-color: #0e6198; }
            #stbPending { color: #4ec994; font-size: 9pt; letter-spacing: 1px; padding: 0 8px; }
            #leftPanel { background: #252526; border-right: 1px solid #1a1a1a; }
            #sectionHeader { background: #2d2d30; border-bottom: 1px solid #1a1a1a; border-top: 1px solid #1a1a1a; }
            #sectionHeaderText { color: #c8a84b; font-size: 9pt; letter-spacing: 2px; padding-left: 4px; }
            #filterRow { background: transparent; border-bottom: 1px solid #2a2a2a; }
            #filterRow:hover { background: #2d2d30; }
            #filterLabel { color: #9d9d9d; font-size: 10pt; letter-spacing: 0.5px; }
            #filterCount { color: #6a6a6a; font-size: 9pt; background: #2d2d30; padding: 1px 5px; border-radius: 2px; }
            #profileListWidget { background: transparent; }
            #centerPanel { background: #1e1e1e; }
            #tableHeaderBar { background: #252526; border-bottom: 1px solid #1a1a1a; }
            #tableHeaderTitle { color: #c8a84b; font-size: 9pt; letter-spacing: 2px; }
            #tableHeaderCount { color: #6a6a6a; font-size: 9pt; letter-spacing: 1px; padding-left: 8px; }
            QTableWidget {
                background-color: #1e1e1e;
                alternate-background-color: #252526;
                color: #c8c8c8;
                border: none;
                gridline-color: transparent;
                font-family: 'Consolas', monospace;
                font-size: 10pt;
                selection-background-color: #094771;
                selection-color: #ffffff;
            }
            QTableWidget::item { padding: 3px 6px; border-bottom: 1px solid #2a2a2a; }
            QTableWidget::item:selected { background-color: #094771; color: #fff; }
            QHeaderView { background: #252526; }
            QHeaderView::section {
                background-color: #252526; color: #c8a84b;
                border: none; border-bottom: 1px solid #1a1a1a;
                border-right: 1px solid #2a2a2a;
                padding: 4px 6px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #progressPanel { background: #252526; border-top: 1px solid #1a1a1a; }
            #progressLabel { color: #c8a84b; font-size: 9pt; letter-spacing: 1px; }
            #etaLabel { color: #4ec994; font-size: 9pt; letter-spacing: 1px; }
            #globalProgress { background: #3c3c3c; border: none; border-radius: 0; }
            #globalProgress::chunk { background-color: #c8a84b; border-radius: 0; }
            #rightPanel { background: #252526; border-left: 1px solid #1a1a1a; }
            #logView {
                background: #1e1e1e; color: #6a9955;
                border: none; font-family: 'Consolas', monospace;
                font-size: 10pt; padding: 4px 6px;
            }
            #logClearBtn {
                background: #3c3c3c; color: #6a6a6a; border: 1px solid #555;
                border-radius: 0; font-size: 9pt; font-family: 'Consolas', monospace;
            }
            #logClearBtn:hover { color: #c8c8c8; border-color: #777; }
            #actionBar { background: #2d2d30; border-top: 1px solid #1a1a1a; }
            #abBtn {
                background: #3c3c3c; color: #9d9d9d; border: 1px solid #555;
                border-radius: 0; padding: 0 10px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #abBtn:hover { border-color: #c8a84b; color: #d4d4d4; }
            #abBtnPrimary {
                background: #094771; color: #9cdcfe; border: 1px solid #0e6198;
                border-radius: 0; padding: 0 10px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #abBtnPrimary:hover { background: #0d5a8e; color: #fff; border-color: #1e90d0; }
            #abBtnDanger {
                background: #4a1a1a; color: #f48771; border: 1px solid #6a2a2a;
                border-radius: 0; padding: 0 10px; font-size: 9pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            #abBtnDanger:hover { background: #5a2020; border-color: #a03030; }
            #abSep { color: #3a3a3a; max-width: 1px; margin: 4px 4px; }
            #bottomStatus { background: #007acc; border-top: none; }
            #sbItem { color: #ffffff; font-size: 9pt; letter-spacing: 1px; padding: 0 8px; }
            #sbSep { color: #1a8fd1; max-width: 1px; margin: 2px 0; }
            QScrollBar:vertical { background: #252526; width: 8px; border: none; }
            QScrollBar::handle:vertical { background: #4a4a4a; border-radius: 4px; min-height: 20px; }
            QScrollBar::handle:vertical:hover { background: #6a6a6a; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar:horizontal { background: #252526; height: 8px; border: none; }
            QScrollBar::handle:horizontal { background: #4a4a4a; border-radius: 4px; }
            QDialog { background: #252526; }
            QLineEdit {
                background: #3c3c3c; color: #d4d4d4; border: 1px solid #555;
                border-radius: 0; padding: 4px 8px; font-size: 11pt;
                font-family: 'Consolas', monospace;
            }
            QLineEdit:focus { border-color: #007acc; }
            QComboBox {
                background: #3c3c3c; color: #d4d4d4; border: 1px solid #555;
                border-radius: 0; padding: 4px 8px; font-size: 11pt;
            }
            QComboBox:hover { border-color: #007acc; }
            QComboBox::drop-down { border: none; width: 18px; }
            QPushButton {
                background: #3c3c3c; color: #c8c8c8; border: 1px solid #555;
                border-radius: 0; padding: 5px 14px; font-size: 10pt; letter-spacing: 1px;
                font-family: 'Consolas', monospace;
            }
            QPushButton:hover { border-color: #007acc; color: #fff; }
            QPushButton:checked { background: #094771; color: #4ec994; border-color: #0e6198; }
            QCheckBox { color: #9d9d9d; font-size: 11pt; }
            QLabel { color: #9d9d9d; }
            QSpinBox {
                background: #3c3c3c; color: #d4d4d4; border: 1px solid #555;
                border-radius: 0; padding: 3px 6px; font-size: 11pt;
            }
            QFormLayout QLabel { color: #9d9d9d; font-size: 11pt; }
        """)
