"""
dry_run.py
==========
Analyzes the ingest plan WITHOUT touching the disk.
Returns a DryRunPlan with everything the preview dialog needs.
"""

from dataclasses import dataclass, field
from pathlib import Path

# ── Result per item ────────────────────────────────────────────────────────


@dataclass
class DryRunItem:
    """Plan for a single file or sequence."""

    # Identification
    filename: str
    is_sequence: bool
    frame_count: int  # 0 for a single file
    frame_range: str  # "" for a single file
    asset_type: str
    show: str
    seq: str
    shot: str
    version: str

    # Destination
    dest_path: str  # destination folder
    dest_exists: bool  # the folder already exists on disk

    # Conflicts
    conflicting_files: list[str] = field(default_factory=list)  # files that are already there

    # Size
    size_bytes: int = 0

    # Item status
    status: str = "auto"  # "auto", "review", "error"
    issue: str = ""  # description of the problem, if any

    @property
    def size_mb(self) -> float:
        return self.size_bytes / (1024 * 1024)

    @property
    def size_display(self) -> str:
        b = self.size_bytes
        if b == 0:
            return "—"
        if b < 1024:
            return f"{b} B"
        if b < 1024**2:
            return f"{b / 1024:.1f} KB"
        if b < 1024**3:
            return f"{b / 1024**2:.1f} MB"
        return f"{b / 1024**3:.2f} GB"

    @property
    def has_conflicts(self) -> bool:
        return len(self.conflicting_files) > 0

    @property
    def needs_create(self) -> bool:
        return not self.dest_exists


# ── Full plan ──────────────────────────────────────────────────────────


@dataclass
class DryRunPlan:
    items: list[DryRunItem] = field(default_factory=list)

    @property
    def total_size_bytes(self) -> int:
        return sum(i.size_bytes for i in self.items)

    @property
    def total_size_display(self) -> str:
        b = self.total_size_bytes
        if b == 0:
            return "—"
        if b < 1024**2:
            return f"{b / 1024:.1f} KB"
        if b < 1024**3:
            return f"{b / 1024**2:.1f} MB"
        return f"{b / 1024**3:.2f} GB"

    @property
    def folders_to_create(self) -> list[str]:
        seen = set()
        result = []
        for item in self.items:
            if item.dest_path and not item.dest_exists:
                if item.dest_path not in seen:
                    seen.add(item.dest_path)
                    result.append(item.dest_path)
        return result

    @property
    def conflict_count(self) -> int:
        return sum(1 for i in self.items if i.has_conflicts)

    @property
    def review_count(self) -> int:
        return sum(1 for i in self.items if i.status == "review")

    @property
    def auto_count(self) -> int:
        return sum(1 for i in self.items if i.status == "auto")

    @property
    def all_folders(self) -> list[tuple[str, bool]]:
        """List of (path, exists) for every unique destination."""
        seen = {}
        for item in self.items:
            if item.dest_path and item.dest_path not in seen:
                seen[item.dest_path] = item.dest_exists
        return list(seen.items())


# ── Analyzer ──────────────────────────────────────────────────────────────


def build_dry_run(rows: list) -> DryRunPlan:
    """
    Takes a list of IncomingRow and builds the DryRunPlan.
    Only includes rows that have not been ingested yet.
    """
    plan = DryRunPlan()

    for row in rows:
        if row.ingested:
            continue

        p = row.parsed

        # Compute the real size
        size = _calc_size(p)

        # Check the destination
        dest_path = row.dest_path or ""
        dest_exists = Path(dest_path).exists() if dest_path else False

        # Look for conflicts
        conflicts = []
        if dest_path and dest_exists:
            conflicts = _find_conflicts(p, dest_path)

        item = DryRunItem(
            filename=p.filename,
            is_sequence=p.is_sequence,
            frame_count=p.frame_count if p.is_sequence else 0,
            frame_range=p.frame_range if p.is_sequence else "",
            asset_type=(p.asset_type or "—").upper(),
            show=p.show or "—",
            seq=p.seq or "—",
            shot=p.shot or "—",
            version=f"v{p.version}" if p.version else "—",
            dest_path=dest_path,
            dest_exists=dest_exists,
            conflicting_files=conflicts,
            size_bytes=size,
            status=row.status,
            issue=_describe_issue(row, conflicts),
        )
        plan.items.append(item)

    return plan


def _calc_size(parsed) -> int:
    """Compute the total size of all the item's files."""
    total = 0
    paths = parsed.all_paths
    for fp in paths:
        try:
            s = Path(fp).stat().st_size
            total += s
        except (OSError, FileNotFoundError):
            pass
    return total


def _find_conflicts(parsed, dest_path: str) -> list[str]:
    """Find files that already exist at the destination."""
    dest = Path(dest_path)
    conflicts = []
    for src_path in parsed.all_paths:
        src = Path(src_path)
        candidate = dest / src.name
        if candidate.exists():
            conflicts.append(str(candidate))
    return conflicts


def _describe_issue(row, conflicts: list[str]) -> str:
    p = row.parsed
    issues = []
    if not row.dest_path:
        issues.append("No destination — needs manual assignment")
    if row.status == "review":
        if p.needs_review:
            issues.append(p.review_reason or "Needs review")
    if p.is_sequence and p.missing_frames:
        n = len(p.missing_frames)
        issues.append(f"{n} missing frame{'s' if n > 1 else ''}")
    if conflicts:
        issues.append(f"{len(conflicts)} file conflict{'s' if len(conflicts) > 1 else ''}")
    return "  ·  ".join(issues)
