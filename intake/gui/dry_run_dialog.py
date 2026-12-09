"""
DryRunDialog
============
Shows the full ingest plan before running it.
Folder tree, total size, conflicts and an Execute button.
"""

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QBrush, QColor, QFont
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from intake.core.dry_run import DryRunItem, DryRunPlan

# ── Colours ────────────────────────────────────────────────────────────────
C_OK = "#52b788"
C_CREATE = "#7eb8f7"
C_CONFLICT = "#e07070"
C_WARN = "#f4a261"
C_MUTED = "#555"
C_DIM = "#3a3a3a"

BG_OK = "#1a2e22"
BG_CREATE = "#1a2a3a"
BG_CONFLICT = "#2e1a1a"
BG_WARN = "#2e2010"
BG_BASE = "#1e1e1e"


class DryRunDialog(QDialog):
    """
    Preview dialog for the ingest plan.
    Signal: accepted() -> the user wants to run it.
    """

    def __init__(self, plan: DryRunPlan, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.accepted_execute = False

        self.setWindowTitle("Ingest Plan Preview  ·  Dry Run")
        self.setMinimumSize(920, 640)
        self.resize(1060, 720)
        self.setModal(True)

        self._build_ui()
        self._apply_theme()
        self._populate()

    # ── UI ─────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──
        root.addWidget(self._build_header())

        # ── Summary bar ──
        root.addWidget(self._build_summary())

        # ── Main tree ──
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(14, 10, 14, 6)
        body_lay.setSpacing(6)

        lbl = QLabel("FOLDER STRUCTURE  ·  FILES TO MOVE")
        lbl.setObjectName("sectionLabel")
        body_lay.addWidget(lbl)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(["Path / File", "Size", "Status", "Note"])
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 480)
        self.tree.setColumnWidth(1, 90)
        self.tree.setColumnWidth(2, 100)
        self.tree.setSelectionMode(QAbstractItemView.NoSelection)
        self.tree.setRootIsDecorated(True)
        self.tree.setIndentation(16)
        self.tree.setObjectName("planTree")
        body_lay.addWidget(self.tree)

        root.addWidget(body)

        # ── Footer ──
        root.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setObjectName("dlgHeader")
        w.setFixedHeight(48)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(16, 0, 16, 0)

        title = QLabel("DRY RUN  ·  INGEST PLAN PREVIEW")
        title.setObjectName("dlgTitle")
        lay.addWidget(title)

        lay.addStretch()

        sub = QLabel("Review before executing  —  nothing has been moved yet")
        sub.setObjectName("dlgSub")
        lay.addWidget(sub)

        return w

    def _build_summary(self) -> QWidget:
        w = QWidget()
        w.setObjectName("summaryBar")
        w.setFixedHeight(52)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(0)

        def _stat(value, label, color, border_right=True):
            cell = QWidget()
            cell.setObjectName("statCell")
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(20, 6, 20, 6)
            cl.setSpacing(1)
            vl = QLabel(str(value))
            vl.setObjectName("statValue")
            vl.setStyleSheet(f"color: {color};")
            ll = QLabel(label)
            ll.setObjectName("statLabel")
            cl.addWidget(vl, alignment=Qt.AlignHCenter)
            cl.addWidget(ll, alignment=Qt.AlignHCenter)
            if border_right:
                cell.setStyleSheet("#statCell { border-right: 1px solid #2a2a2a; }")
            return cell

        p = self.plan
        lay.addWidget(_stat(p.auto_count, "auto", C_OK))
        lay.addWidget(_stat(p.review_count, "need review", C_WARN))
        lay.addWidget(_stat(p.conflict_count, "conflicts", C_CONFLICT))
        lay.addWidget(_stat(len(p.folders_to_create), "new folders", C_CREATE))
        lay.addWidget(_stat(p.total_size_display, "total size", "#aaa", border_right=False))
        lay.addStretch()

        return w

    def _build_footer(self) -> QWidget:
        w = QWidget()
        w.setObjectName("dlgFooter")
        w.setFixedHeight(54)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(8)

        # Legend
        for color, text in [
            (C_OK, "✓  Folder exists — ready"),
            (C_CREATE, "●  New folder will be created"),
            (C_CONFLICT, "⚠  File conflict — will rename with timestamp"),
            (C_WARN, "⚠  Needs review — not included in execute"),
        ]:
            dot = QLabel(f"<span style='color:{color};'>{text}</span>")
            dot.setObjectName("legendItem")
            lay.addWidget(dot)
            sep = QFrame()
            sep.setFrameShape(QFrame.VLine)
            sep.setStyleSheet("color: #2a2a2a; max-width: 1px;")
            lay.addWidget(sep)

        lay.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("cancelBtn")
        self.btn_cancel.setFixedWidth(90)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_execute = QPushButton("▶  Execute Ingest")
        self.btn_execute.setObjectName("executeBtn")
        self.btn_execute.setFixedWidth(150)
        self.btn_execute.setEnabled(self.plan.auto_count > 0)
        self.btn_execute.clicked.connect(self._execute)

        lay.addWidget(self.btn_cancel)
        lay.addWidget(self.btn_execute)

        return w

    # ── Populate tree ──────────────────────────────────────────────────────

    def _populate(self):
        """Build the tree grouped by destination folder."""
        self.tree.clear()

        # Group items by destination folder
        groups: dict[str, list[DryRunItem]] = {}
        no_dest: list[DryRunItem] = []

        for item in self.plan.items:
            if not item.dest_path:
                no_dest.append(item)
            else:
                groups.setdefault(item.dest_path, []).append(item)

        # Render each group
        for dest_path, items in sorted(groups.items()):
            self._add_folder_node(dest_path, items)

        # Items with no destination
        if no_dest:
            unset = QTreeWidgetItem(self.tree)
            unset.setText(0, "⚠  No destination assigned")
            unset.setForeground(0, QBrush(QColor(C_CONFLICT)))
            unset.setBackground(0, QBrush(QColor(BG_CONFLICT)))
            for item in no_dest:
                self._add_file_node(unset, item)
            unset.setExpanded(True)

        self.tree.expandAll()

    def _add_folder_node(self, dest_path: str, items: list[DryRunItem]):
        """Folder node with its child files."""
        exists = Path(dest_path).exists()
        has_conflict = any(i.has_conflicts for i in items)
        total_size = sum(i.size_bytes for i in items)

        # Pick colour and icon
        if has_conflict:
            icon, fg, bg = "⚠", C_CONFLICT, BG_CONFLICT
            status_text = "CONFLICT"
        elif exists:
            icon, fg, bg = "●", C_OK, BG_OK
            status_text = "EXISTS"
        else:
            icon, fg, bg = "+", C_CREATE, BG_CREATE
            status_text = "WILL CREATE"

        folder_node = QTreeWidgetItem(self.tree)
        folder_node.setText(0, f"{icon}  {dest_path}")
        folder_node.setText(1, _fmt_size(total_size))
        folder_node.setText(2, status_text)
        folder_node.setText(3, f"{len(items)} file{'s' if len(items) != 1 else ''}")

        folder_node.setForeground(0, QBrush(QColor(fg)))
        folder_node.setForeground(2, QBrush(QColor(fg)))
        for col in range(4):
            folder_node.setBackground(col, QBrush(QColor(bg)))

        folder_node.setFont(0, QFont("Consolas", 9, QFont.Bold))

        for item in items:
            self._add_file_node(folder_node, item)

    def _add_file_node(self, parent: QTreeWidgetItem, item: DryRunItem):
        """Leaf node for a file or sequence."""
        node = QTreeWidgetItem(parent)

        # Name + type
        if item.is_sequence:
            name_str = f"  ▸  {item.filename}   [{item.frame_range}  ·  {item.frame_count} frames]"
        else:
            name_str = f"  ·  {item.filename}"

        node.setText(0, name_str)
        node.setText(1, item.size_display)

        # Status
        if item.status == "review":
            node.setText(2, "REVIEW")
            node.setForeground(2, QBrush(QColor(C_WARN)))
            fg = C_WARN
        elif item.has_conflicts:
            node.setText(2, "CONFLICT")
            node.setForeground(2, QBrush(QColor(C_CONFLICT)))
            fg = C_CONFLICT
        else:
            node.setText(2, "OK")
            node.setForeground(2, QBrush(QColor(C_OK)))
            fg = C_MUTED

        node.setForeground(0, QBrush(QColor(fg)))
        node.setForeground(1, QBrush(QColor(C_MUTED)))

        # Note
        if item.issue:
            node.setText(3, item.issue)
            node.setForeground(
                3, QBrush(QColor(C_WARN if "conflict" not in item.issue.lower() else C_CONFLICT))
            )

        # Conflict sub-nodes
        if item.has_conflicts:
            for cf in item.conflicting_files[:5]:
                cf_node = QTreeWidgetItem(node)
                cf_name = Path(cf).name
                cf_node.setText(0, f"      ⚡  {cf_name}  →  will rename with timestamp")
                cf_node.setForeground(0, QBrush(QColor(C_CONFLICT)))
                cf_node.setFont(0, QFont("Consolas", 8))
            if len(item.conflicting_files) > 5:
                more = QTreeWidgetItem(node)
                more.setText(0, f"      … +{len(item.conflicting_files) - 5} more conflicts")
                more.setForeground(0, QBrush(QColor(C_CONFLICT)))

    # ── Execute ────────────────────────────────────────────────────────────

    def _execute(self):
        self.accepted_execute = True
        self.accept()

    # ── Theme ──────────────────────────────────────────────────────────────

    def _apply_theme(self):
        self.setStyleSheet("""
            QDialog, QWidget {
                background-color: #1e1e1e;
                color: #c0c0c0;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10pt;
            }

            /* Header */
            #dlgHeader {
                background-color: #181818;
                border-bottom: 1px solid #111;
            }
            #dlgTitle {
                color: #e0e0e0;
                font-size: 11pt;
                font-weight: bold;
                letter-spacing: 2px;
            }
            #dlgSub {
                color: #444;
                font-size: 9pt;
                font-style: italic;
            }

            /* Summary */
            #summaryBar {
                background-color: #1a1a1a;
                border-bottom: 2px solid #111;
            }
            #statValue {
                font-size: 15pt;
                font-weight: bold;
                font-family: 'Consolas', monospace;
            }
            #statLabel {
                font-size: 8pt;
                color: #444;
                letter-spacing: 1px;
            }

            /* Section label */
            #sectionLabel {
                color: #4a7ba7;
                font-size: 8pt;
                font-weight: bold;
                letter-spacing: 1px;
            }

            /* Tree */
            #planTree {
                background-color: #181818;
                alternate-background-color: #1c1c1c;
                border: 1px solid #2a2a2a;
                border-radius: 4px;
                font-family: 'Consolas', 'Cascadia Code', monospace;
                font-size: 9pt;
                color: #888;
                show-decoration-selected: 0;
            }
            #planTree::item {
                padding: 3px 4px;
                border: none;
            }
            #planTree::item:selected {
                background-color: transparent;
            }
            QHeaderView::section {
                background-color: #141414;
                color: #4a7ba7;
                border: none;
                border-bottom: 1px solid #2a2a2a;
                border-right: 1px solid #222;
                padding: 5px 8px;
                font-size: 8pt;
                font-weight: bold;
                letter-spacing: 1px;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTreeWidget::branch {
                background-color: transparent;
            }

            /* Footer */
            #dlgFooter {
                background-color: #181818;
                border-top: 1px solid #111;
            }
            #legendItem {
                font-size: 8pt;
                color: #444;
            }

            /* Buttons */
            #executeBtn {
                background-color: #1e3a5f;
                color: #7eb8f7;
                border: 1px solid #2a5282;
                padding: 8px 18px;
                border-radius: 3px;
                font-size: 10pt;
                font-weight: bold;
            }
            #executeBtn:hover   { background-color: #264d7a; border-color: #4a7ba7; }
            #executeBtn:pressed { background-color: #162d4a; }
            #executeBtn:disabled {
                background-color: #1c1c1c;
                color: #333;
                border-color: #2a2a2a;
            }

            #cancelBtn {
                background-color: #2c2c2c;
                color: #888;
                border: 1px solid #3a3a3a;
                padding: 8px 14px;
                border-radius: 3px;
                font-size: 10pt;
            }
            #cancelBtn:hover { background-color: #363636; color: #aaa; }

            QScrollBar:vertical {
                background: #181818; width: 8px; border: none;
            }
            QScrollBar::handle:vertical {
                background: #3a3a3a; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::handle:vertical:hover { background: #4a4a4a; }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
        """)


def _fmt_size(b: int) -> str:
    if b == 0:
        return "—"
    if b < 1024:
        return f"{b} B"
    if b < 1024**2:
        return f"{b / 1024:.1f} KB"
    if b < 1024**3:
        return f"{b / 1024**2:.1f} MB"
    return f"{b / 1024**3:.2f} GB"
