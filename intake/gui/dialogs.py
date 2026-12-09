"""Sequence detail and manual assignment dialogs."""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from intake.core.parser import ParsedFile


#  Sequence detail dialog
class SeqDetailDialog(QDialog):
    def __init__(self, parsed: ParsedFile, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sequence Detail")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(16, 16, 16, 16)

        def row(label, value, color=None):
            h = QHBoxLayout()
            lbl = QLabel(f"<b>{label}</b>")
            lbl.setFixedWidth(130)
            val = QLabel(str(value))
            if color:
                val.setStyleSheet(f"color: {color};")
            h.addWidget(lbl)
            h.addWidget(val)
            h.addStretch()
            layout.addLayout(h)

        row("Pattern:", parsed.sequence_pattern, "#7eb8f7")
        row("Frame range:", parsed.frame_range, "#52b788")
        row("Total frames:", parsed.frame_count)
        row("Asset type:", (parsed.asset_type or "—").upper())
        row("Show:", parsed.show or "—")
        row("Sequence:", parsed.seq or "—")
        row("Shot:", parsed.shot or "—")
        row("Version:", f"v{parsed.version}" if parsed.version else "—")

        if parsed.missing_frames:
            miss_label = QLabel(f"<b>Missing frames ({len(parsed.missing_frames)}):</b>")
            miss_label.setStyleSheet("color: #e07070;")
            layout.addWidget(miss_label)

            # Show at most 20 missing frames
            shown = parsed.missing_frames[:20]
            text = "  " + ", ".join(str(f) for f in shown)
            if len(parsed.missing_frames) > 20:
                text += f"  … (+{len(parsed.missing_frames) - 20} more)"
            miss_val = QLabel(text)
            miss_val.setStyleSheet("color: #e07070; font-family: monospace;")
            miss_val.setWordWrap(True)
            layout.addWidget(miss_val)
        else:
            ok = QLabel("No missing frames ✓")
            ok.setStyleSheet("color: #52b788;")
            layout.addWidget(ok)

        layout.addStretch()
        btn = QPushButton("Close")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn, alignment=Qt.AlignRight)


#  Manual assignment dialog
class ManualAssignDialog(QDialog):
    def __init__(self, parsed: ParsedFile, rules: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manual Assignment")
        self.setMinimumWidth(500)
        self.rules = rules

        layout = QFormLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        lbl = QLabel(f"<b>{parsed.filename}</b>")
        lbl.setStyleSheet("color: #f4a261; font-size: 11pt;")
        layout.addRow("File:", lbl)

        if parsed.is_sequence:
            seq_lbl = QLabel(f"{parsed.frame_count} frames  ·  {parsed.frame_range}")
            seq_lbl.setStyleSheet("color: #7eb8f7;")
            layout.addRow("Sequence:", seq_lbl)

        if parsed.review_reason:
            r = QLabel(parsed.review_reason)
            r.setStyleSheet("color: #aaa; font-style: italic;")
            layout.addRow("Reason:", r)

        layout.addRow(QLabel(""))

        self.show_edit = QLineEdit(parsed.show or "")
        self.show_edit.setPlaceholderText("e.g., ABC")
        layout.addRow("SHOW:", self.show_edit)

        self.seq_edit = QLineEdit(parsed.seq or "")
        self.seq_edit.setPlaceholderText("e.g., SQ010")
        layout.addRow("Sequence:", self.seq_edit)

        self.shot_edit = QLineEdit(parsed.shot or "")
        self.shot_edit.setPlaceholderText("e.g., SH020")
        layout.addRow("Shot:", self.shot_edit)

        self.type_combo = QComboBox()
        for key, info in rules["asset_types"].items():
            self.type_combo.addItem(f"{key}  ({info['label']})", key)
        if parsed.asset_type:
            idx = self.type_combo.findData(parsed.asset_type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)
        layout.addRow("Asset type:", self.type_combo)

        self.version_edit = QLineEdit(parsed.version or "001")
        layout.addRow("Version:", self.version_edit)

        self.root_edit = QLineEdit("")
        self.root_edit.setPlaceholderText("e.g., P:/  or  //NAS/projects/")
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse)
        root_row = QHBoxLayout()
        root_row.addWidget(self.root_edit)
        root_row.addWidget(browse_btn)
        layout.addRow("Project root:", root_row)

        self.struct_combo = QComboBox()
        self.struct_combo.addItems(["sequence_based", "episodic", "date_bucketed"])
        layout.addRow("Structure:", self.struct_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Select project root")
        if d:
            self.root_edit.setText(d)

    def get_values(self) -> dict:
        seq = self.seq_edit.text().strip().upper()
        shot = self.shot_edit.text().strip().upper()
        if seq and not seq.startswith("SQ"):
            seq = f"SQ_{seq}"
        if shot and not shot.startswith("SH"):
            shot = f"SH_{shot}"
        return {
            "show": self.show_edit.text().strip().upper(),
            "seq": seq,
            "shot": shot,
            "asset_type": self.type_combo.currentData(),
            "version": self.version_edit.text().strip().zfill(3),
            "root": self.root_edit.text().strip(),
            "structure": self.struct_combo.currentText(),
        }
