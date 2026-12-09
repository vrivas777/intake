"""Dialog to manage project profiles: list on the left, edit form on the right."""

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from intake.gui.profile_form import ProfileForm
from intake.profiles import ProfileStore

# ── Manager Dialog ─────────────────────────────────────────────────────────


class ProfileManagerDialog(QDialog):
    """
    Full dialog to manage profiles.
    List on the left, edit form on the right.
    """

    profile_selected = pyqtSignal(str, dict)  # name, profile dict

    def __init__(self, store: ProfileStore, parent=None):
        super().__init__(parent)
        self.store = store
        self._editing_name = None  # original name while editing

        self.setWindowTitle("Project Profiles")
        self.setMinimumSize(700, 440)
        self.resize(780, 480)
        self.setModal(True)

        self._build_ui()
        self._apply_theme()
        self._refresh_list()

    # ── UI ─────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Left: list + list buttons ──
        left = QWidget()
        left.setObjectName("profileLeft")
        left.setFixedWidth(240)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)

        list_header = QLabel("  Profiles")
        list_header.setObjectName("listHeader")
        list_header.setFixedHeight(38)
        ll.addWidget(list_header)

        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setObjectName("hDiv")
        ll.addWidget(div)

        self.profile_list = QListWidget()
        self.profile_list.setObjectName("profileList")
        self.profile_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.profile_list.currentRowChanged.connect(self._on_list_select)
        ll.addWidget(self.profile_list)

        div2 = QFrame()
        div2.setFrameShape(QFrame.HLine)
        div2.setObjectName("hDiv")
        ll.addWidget(div2)

        list_btns = QHBoxLayout()
        list_btns.setContentsMargins(8, 6, 8, 6)
        self.btn_new = QPushButton("+ New")
        self.btn_delete = QPushButton("Delete")
        self.btn_new.setObjectName("listBtn")
        self.btn_delete.setObjectName("listBtnDanger")
        self.btn_new.clicked.connect(self._new_profile)
        self.btn_delete.clicked.connect(self._delete_profile)
        list_btns.addWidget(self.btn_new)
        list_btns.addWidget(self.btn_delete)
        ll.addLayout(list_btns)

        root.addWidget(left)

        # Vertical divider
        vdiv = QFrame()
        vdiv.setFrameShape(QFrame.VLine)
        vdiv.setObjectName("vDiv")
        root.addWidget(vdiv)

        # ── Right: form + action buttons ──
        right = QWidget()
        right.setObjectName("profileRight")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(20, 16, 20, 0)
        rl.setSpacing(12)

        self.form_title = QLabel("Select a profile or create a new one")
        self.form_title.setObjectName("formTitle")
        rl.addWidget(self.form_title)

        div3 = QFrame()
        div3.setFrameShape(QFrame.HLine)
        div3.setObjectName("hDivLight")
        rl.addWidget(div3)

        self.form = ProfileForm()
        self.form.setEnabled(False)
        rl.addWidget(self.form)

        rl.addStretch()

        # Footer buttons
        footer_div = QFrame()
        footer_div.setFrameShape(QFrame.HLine)
        footer_div.setObjectName("hDiv")
        rl.addWidget(footer_div)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 8, 0, 12)

        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.setObjectName("cancelBtn")
        self.btn_cancel.setFixedWidth(80)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("Save Profile")
        self.btn_save.setObjectName("saveBtn")
        self.btn_save.setFixedWidth(120)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_profile)

        self.btn_activate = QPushButton("✓  Set Active")
        self.btn_activate.setObjectName("activateBtn")
        self.btn_activate.setFixedWidth(120)
        self.btn_activate.setEnabled(False)
        self.btn_activate.clicked.connect(self._activate_profile)

        footer.addWidget(self.btn_cancel)
        footer.addStretch()
        footer.addWidget(self.btn_save)
        footer.addWidget(self.btn_activate)
        rl.addLayout(footer)

        root.addWidget(right)

        self.form.changed.connect(self._on_form_changed)

    # ── List management ────────────────────────────────────────────────────

    def _refresh_list(self):
        self.profile_list.clear()
        active = self.store.active_name()
        for name in self.store.names():
            item = QListWidgetItem(name)
            if name == active:
                item.setForeground(QColor("#52b788"))
                item.setText(f"✓  {name}")
            self.profile_list.addItem(item)

    def _on_list_select(self, row: int):
        if row < 0:
            self.form.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.btn_activate.setEnabled(False)
            return

        raw_name = self.profile_list.item(row).text().lstrip("✓ ").strip()
        profile = self.store.get(raw_name)
        self._editing_name = raw_name

        self.form.setEnabled(True)
        self.form.load(raw_name, profile)
        self.form_title.setText(f"Editing: {raw_name}")
        self.btn_activate.setEnabled(raw_name != self.store.active_name())
        self.btn_save.setEnabled(True)

    def _new_profile(self):
        self.profile_list.clearSelection()
        self._editing_name = None
        self.form.setEnabled(True)
        self.form.clear()
        self.form_title.setText("New profile")
        self.btn_save.setEnabled(True)
        self.btn_activate.setEnabled(False)
        self.form.name_edit.setFocus()

    def _delete_profile(self):
        row = self.profile_list.currentRow()
        if row < 0:
            return
        raw_name = self.profile_list.item(row).text().lstrip("✓ ").strip()
        reply = QMessageBox.question(
            self, "Delete Profile", f'Delete profile  "{raw_name}"?', QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.store.remove(raw_name)
            self._refresh_list()
            self.form.clear()
            self.form.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.btn_activate.setEnabled(False)
            self.form_title.setText("Select a profile or create a new one")

    def _on_form_changed(self):
        self.btn_save.setEnabled(self.form.is_valid())

    def _save_profile(self):
        new_name = self.form.get_name()
        profile = self.form.get_profile()

        if not new_name:
            QMessageBox.warning(self, "Missing name", "Profile name is required.")
            return
        if not profile["root"]:
            QMessageBox.warning(self, "Missing root", "Project root is required.")
            return

        if self._editing_name and self._editing_name != new_name:
            # Rename
            self.store.remove(self._editing_name)

        self.store.add(new_name, profile)
        self._editing_name = new_name
        self._refresh_list()
        self.form_title.setText(f"Editing: {new_name}")
        self.btn_activate.setEnabled(new_name != self.store.active_name())

    def _activate_profile(self):
        if not self._editing_name:
            return
        self.store.set_active(self._editing_name)
        self._refresh_list()
        self.btn_activate.setEnabled(False)
        profile = self.store.get(self._editing_name)
        self.profile_selected.emit(self._editing_name, profile)

    # ── Theme ──────────────────────────────────────────────────────────────

    def _apply_theme(self):
        self.setStyleSheet("""
            QDialog, QWidget {
                background-color: #1e1e1e;
                color: #c0c0c0;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10pt;
            }
            #profileLeft  { background-color: #181818; }
            #profileRight { background-color: #1e1e1e; }

            #listHeader {
                color: #4a7ba7;
                font-size: 9pt;
                font-weight: bold;
                letter-spacing: 1px;
                background-color: #141414;
            }
            #profileList {
                background-color: #181818;
                border: none;
                color: #aaa;
                font-size: 10pt;
            }
            #profileList::item { padding: 8px 12px; border-bottom: 1px solid #222; }
            #profileList::item:selected { background-color: #1e3a5f; color: #e0e0e0; }
            #profileList::item:hover    { background-color: #242424; }

            #hDiv      { background-color: #111; max-height: 1px; border: none; }
            #hDivLight { background-color: #2a2a2a; max-height: 1px; border: none; }
            #vDiv      { background-color: #111; max-width: 1px; border: none; }

            #formTitle {
                color: #888;
                font-size: 9pt;
                font-style: italic;
            }

            QLabel { color: #888; font-size: 9pt; }
            QLineEdit {
                background-color: #2c2c2c;
                color: #bbb;
                border: 1px solid #3a3a3a;
                padding: 5px 8px;
                border-radius: 3px;
                font-size: 9pt;
            }
            QLineEdit:focus  { border-color: #4a7ba7; }
            QLineEdit:disabled { color: #444; background-color: #222; }
            QComboBox {
                background-color: #2c2c2c;
                color: #bbb;
                border: 1px solid #3a3a3a;
                padding: 4px 8px;
                border-radius: 3px;
                font-size: 9pt;
            }
            QComboBox:disabled { color: #444; }
            QComboBox::drop-down { border: none; width: 18px; }
            QComboBox QAbstractItemView {
                background-color: #2c2c2c;
                color: #bbb;
                selection-background-color: #1e3a5f;
            }

            #listBtn {
                background-color: #2c2c2c;
                color: #aaa;
                border: 1px solid #3a3a3a;
                padding: 5px 10px;
                border-radius: 3px;
                font-size: 9pt;
            }
            #listBtn:hover { background-color: #363636; color: #ccc; }
            #listBtnDanger {
                background-color: #2c1a1a;
                color: #e07070;
                border: 1px solid #5a2a2a;
                padding: 5px 10px;
                border-radius: 3px;
                font-size: 9pt;
            }
            #listBtnDanger:hover { background-color: #3a2020; }

            #saveBtn {
                background-color: #1e3a5f;
                color: #7eb8f7;
                border: 1px solid #2a5282;
                padding: 7px 14px;
                border-radius: 3px;
                font-size: 9pt;
                font-weight: bold;
            }
            #saveBtn:hover    { background-color: #264d7a; }
            #saveBtn:disabled { background-color: #1c1c1c; color: #333; border-color: #2a2a2a; }

            #activateBtn {
                background-color: #1a3020;
                color: #52b788;
                border: 1px solid #2d6a4f;
                padding: 7px 14px;
                border-radius: 3px;
                font-size: 9pt;
                font-weight: bold;
            }
            #activateBtn:hover    { background-color: #22402a; }
            #activateBtn:disabled { background-color: #1c1c1c; color: #333; border-color: #2a2a2a; }

            #cancelBtn {
                background-color: #2c2c2c;
                color: #888;
                border: 1px solid #3a3a3a;
                padding: 7px 14px;
                border-radius: 3px;
                font-size: 9pt;
            }
            #cancelBtn:hover { color: #aaa; }

            #cfgBtn {
                background-color: #2c2c2c;
                color: #aaa;
                border: 1px solid #3a3a3a;
                padding: 5px 10px;
                border-radius: 3px;
                font-size: 9pt;
            }
            #cfgBtn:hover { background-color: #363636; }

            QScrollBar:vertical {
                background: #181818; width: 8px; border: none;
            }
            QScrollBar::handle:vertical {
                background: #3a3a3a; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::handle:vertical:hover { background: #4a4a4a; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
