"""Inline form to create or edit one project profile."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QPushButton, QWidget

# ── Single profile edit form ───────────────────────────────────────────────


class ProfileForm(QWidget):
    """Inline form to edit/create a profile."""

    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QFormLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        lay.setLabelAlignment(Qt.AlignRight)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g.  ABC — My Short Film")
        lay.addRow("Profile name:", self.name_edit)

        self.show_edit = QLineEdit()
        self.show_edit.setPlaceholderText("e.g.  ABC")
        self.show_edit.setMaximumWidth(120)
        lay.addRow("Show code:", self.show_edit)

        root_row = QHBoxLayout()
        self.root_edit = QLineEdit()
        self.root_edit.setPlaceholderText("e.g.  P:/  or  //NAS/projects/")
        browse = QPushButton("Browse…")
        browse.setObjectName("cfgBtn")
        browse.setFixedWidth(90)
        browse.clicked.connect(self._browse)
        root_row.addWidget(self.root_edit)
        root_row.addWidget(browse)
        lay.addRow("Project root:", root_row)

        self.struct_combo = QComboBox()
        self.struct_combo.addItems(["sequence_based", "episodic", "date_bucketed"])
        self.struct_combo.setFixedWidth(160)
        self.struct_combo.setToolTip(
            "sequence_based  →  /SHOW/sequences/SQxxx/SHxxx/...\n"
            "episodic        →  /SHOW/episodes/EPxx/SQxxx/SHxxx/...\n"
            "date_bucketed   →  /SHOW/reference/YYYY-MM-DD/12PM-1PM/...\n"
            "                   (set photos mode — uses EXIF capture date)"
        )
        lay.addRow("Structure:", self.struct_combo)

        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Optional description")
        lay.addRow("Notes:", self.notes_edit)

        for w in [self.name_edit, self.show_edit, self.root_edit, self.notes_edit]:
            w.textChanged.connect(self.changed.emit)
        self.struct_combo.currentIndexChanged.connect(self.changed.emit)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Select project root")
        if d:
            self.root_edit.setText(d)

    def load(self, name: str, profile: dict):
        self.name_edit.setText(name)
        self.show_edit.setText(profile.get("show", ""))
        self.root_edit.setText(profile.get("root", ""))
        idx = self.struct_combo.findText(profile.get("structure", "sequence_based"))
        self.struct_combo.setCurrentIndex(max(idx, 0))
        self.notes_edit.setText(profile.get("notes", ""))

    def clear(self):
        self.name_edit.clear()
        self.show_edit.clear()
        self.root_edit.clear()
        self.struct_combo.setCurrentIndex(0)
        self.notes_edit.clear()

    def get_name(self) -> str:
        return self.name_edit.text().strip()

    def get_profile(self) -> dict:
        return {
            "root": self.root_edit.text().strip(),
            "structure": self.struct_combo.currentText(),
            "show": self.show_edit.text().strip().upper(),
            "notes": self.notes_edit.text().strip(),
        }

    def is_valid(self) -> bool:
        return bool(self.get_name() and self.get_profile()["root"])
