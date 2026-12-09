import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..paths import rules_path
from .date_extractor import get_capture_date


@dataclass
class ParsedFile:
    """Result of parsing an incoming file (single file or image sequence)."""

    original_path: str  # Single: full path. Sequence: path of the first frame.
    filename: str  # Readable name (display_name for sequences)
    extension: str

    # Extracted metadata
    show: Optional[str] = None
    episode: Optional[str] = None
    seq: Optional[str] = None
    shot: Optional[str] = None
    asset_type: Optional[str] = None
    version: Optional[str] = None

    # Parse status
    matched_pattern: Optional[str] = None
    needs_review: bool = False
    review_reason: str = ""

    # Computed destination
    destination_folder: Optional[str] = None
    destination_path: Optional[str] = None

    # Classification
    file_category: Optional[str] = None

    # ── ARRI camera fields ────────────────────
    arri_date: str = ""  # "2021-05-23"
    arri_cam: str = ""  # "RNDK"

    # ── Image sequence fields ──────────────────
    is_sequence: bool = False
    frame_paths: list = field(default_factory=list)  # every frame path, sorted
    frame_range: str = ""  # "1001-1100"
    frame_count: int = 0
    missing_frames: list = field(default_factory=list)
    sequence_pattern: str = ""  # "ABC_SQ010_SH020_plate_v001.%04d.exr"

    # ── Date-bucketed mode fields ──────────────
    capture_date: Optional[datetime] = None  # Real capture date (EXIF or mtime)
    date_source: str = ""  # "exif_original", "exif_digitized", "mtime"
    date_bucket_path: str = ""  # "2026-05-24/12PM-1PM"

    def is_complete(self) -> bool:
        """True if there is enough info to organize automatically."""
        if self.needs_review:
            return False
        # Date-bucketed mode: only needs show + capture_date
        if self.matched_pattern == "date_bucketed":
            return bool(self.show and self.capture_date)
        # Normal mode: needs the full breakdown
        return bool(self.show and self.seq and self.shot and self.asset_type)

    def summary(self) -> str:
        parts = []
        if self.show:
            parts.append(self.show)
        if self.episode:
            parts.append(self.episode)
        if self.seq:
            parts.append(self.seq)
        if self.shot:
            parts.append(self.shot)
        if self.asset_type:
            parts.append(self.asset_type.upper())
        if self.version:
            parts.append(f"v{self.version}")
        if self.is_sequence and self.frame_range:
            parts.append(f"[{self.frame_range}]")
        return " / ".join(parts) if parts else self.filename

    @property
    def all_paths(self) -> list:
        """Every path to move."""
        if self.is_sequence:
            return list(self.frame_paths)
        return [self.original_path]


class FileParser:
    def __init__(self, rules_file: Optional[str] = None):
        with open(rules_file or rules_path(), "r", encoding="utf-8") as f:
            self.rules = json.load(f)
        self.patterns = self.rules["naming_patterns"]
        self.asset_types = self.rules["asset_types"]
        self.extensions = self.rules["extensions"]
        self._active_show = ""  # Updated from the GUI when the profile changes
        self._date_bucketed_mode = False  # ON when structure_type is "date_bucketed"

    def set_active_show(self, show: str):
        """Call from the GUI when a profile is loaded."""
        self._active_show = show.upper().strip() if show else ""

    def set_structure_mode(self, structure_type: str):
        """
        Call from the GUI when structure_type changes (combo box or profile).
        When it is "date_bucketed", ALL files are organized by capture date
        instead of matching the studio naming regexes.
        """
        self._date_bucketed_mode = structure_type == "date_bucketed"

    # ── Single file ───────────────────────────

    def parse(self, filepath: str) -> ParsedFile:
        """Parse a single file (not a sequence)."""
        path = Path(filepath)
        ext = path.suffix.lower()

        parsed = ParsedFile(
            original_path=str(filepath),
            filename=path.name,
            extension=ext,
        )
        parsed.file_category = self._classify_extension(ext)

        # ── DATE-BUCKETED MODE: overrides everything else ──
        if self._date_bucketed_mode:
            self._apply_date_bucketed(parsed, filepath)
            return parsed

        # ── NORMAL MODE: studio naming regexes ──
        # Strip the frame number from the stem, if present
        # e.g. ABC_SQ010_SH020_plate_v001.1001.exr -> stem = ABC_SQ010_SH020_plate_v001
        stem = path.stem
        dot_frame = re.match(r"^(.+)\.(\d{3,8})$", stem)
        if dot_frame:
            stem = dot_frame.group(1)

        self._match_patterns(parsed, stem, self._active_show)
        return parsed

    # ── Image sequence ────────────────────────

    def parse_sequence(self, seq_info) -> ParsedFile:
        """
        Create a ParsedFile from a SequenceInfo.
        seq_info is a SequenceInfo object from sequence_detector.
        """
        ext = seq_info.extension
        base = seq_info.base_name

        parsed = ParsedFile(
            original_path=seq_info.frame_paths[0] if seq_info.frame_paths else "",
            filename=seq_info.display_name,
            extension=ext,
            is_sequence=True,
            frame_paths=list(seq_info.frame_paths),
            frame_range=seq_info.frame_range,
            frame_count=seq_info.frame_count,
            missing_frames=list(seq_info.missing_frames),
            sequence_pattern=seq_info.pattern,
        )
        parsed.file_category = "image_sequences"

        # ── DATE-BUCKETED MODE: the first frame is the date reference ──
        if self._date_bucketed_mode and parsed.original_path:
            self._apply_date_bucketed(parsed, parsed.original_path)
            return parsed

        # ── NORMAL MODE ──
        self._match_patterns(parsed, base, self._active_show)
        return parsed

    # ── Date-bucketed mode ────────────────────

    def _apply_date_bucketed(self, parsed: ParsedFile, filepath: str):
        """
        Fill ParsedFile with date info instead of the studio naming regexes.
        Uses EXIF DateTimeOriginal, falling back to mtime.
        """
        cd = get_capture_date(filepath)

        parsed.capture_date = cd.dt
        parsed.date_source = cd.source
        parsed.date_bucket_path = cd.bucket_path  # "2026-05-24/12PM-1PM"

        parsed.show = self._active_show.upper() if self._active_show else None
        parsed.asset_type = "reference"
        parsed.version = "001"
        parsed.matched_pattern = "date_bucketed"

        # No seq/shot/episode needed - the destination is built from the date
        parsed.seq = None
        parsed.shot = None
        parsed.episode = None

        if not parsed.show:
            parsed.needs_review = True
            parsed.review_reason = "Show not set — load a project profile first"

    # ── Shared matching logic ─────────────────

    def _match_patterns(self, parsed: ParsedFile, stem: str, active_show: str = ""):
        """Try to match the stem against every known pattern."""
        for pattern in self.patterns:
            if not pattern.get("regex"):
                continue
            match = re.match(pattern["regex"], stem, re.IGNORECASE)
            if match:
                groups = match.groupdict()
                parsed.matched_pattern = pattern["name"]

                # ── ARRI pattern ──────────────────────────────────────────
                if pattern["name"] == "arri_camera":
                    roll = groups.get("seq_num", "001").zfill(3)
                    clip = groups.get("shot_num", "001").zfill(3)
                    date_str = groups.get("date", "")
                    cam = groups.get("cam", "")

                    parsed.show = active_show.upper() if active_show else None
                    parsed.seq = f"SQ{roll}"
                    parsed.shot = f"SH{clip}"
                    parsed.version = self.rules.get("arri_mapping", {}).get("version", "001")
                    parsed.asset_type = "camera_raw"

                    # Enrich the filename with camera and date info
                    if date_str and len(date_str) == 6:
                        y, m, d = date_str[4:], date_str[2:4], date_str[:2]
                        parsed.arri_date = f"20{y}-{m}-{d}"
                    parsed.arri_cam = cam

                    if not parsed.show:
                        parsed.needs_review = True
                        parsed.review_reason = "Show not set — load a project profile first"
                    return

                # ── Standard studio patterns ───────────────────────────────
                parsed.show = groups.get("show", "").upper()
                parsed.episode = groups.get("episode", "").upper() if groups.get("episode") else None
                parsed.seq = groups.get("seq", "").upper()
                parsed.shot = groups.get("shot", "").upper()

                raw_ver = groups.get("version", "001")
                parsed.version = raw_ver.zfill(3) if len(raw_ver) < 3 else raw_ver

                raw_type = groups.get("asset_type", "").lower()
                parsed.asset_type = self._normalize_asset_type(raw_type)

                if not parsed.asset_type:
                    parsed.needs_review = True
                    parsed.review_reason = f"Unknown asset type: '{raw_type}'"
                return

        # No pattern matched
        parsed.needs_review = True
        parsed.review_reason = "Name does not follow any known convention"

        # Fallback by extension
        ext = parsed.extension
        if parsed.file_category == "color":
            parsed.asset_type = "lut" if ext in [".cube", ".3dl"] else "cdl"
        elif parsed.file_category == "audio":
            parsed.asset_type = "audio"
        elif parsed.file_category == "geo":
            parsed.asset_type = "geo"

    # ── Helpers ──────────────────────────────

    def _normalize_asset_type(self, raw: str) -> Optional[str]:
        raw = raw.lower()
        if raw in self.asset_types:
            return raw
        for key in self.asset_types:
            if key in raw or raw in key:
                return key
        return None

    def _classify_extension(self, ext: str) -> str:
        for category, exts in self.extensions.items():
            if ext in exts:
                return category
        return "unknown"

    def build_destination(
        self, parsed: ParsedFile, root: str, structure_type: str = "sequence_based"
    ) -> Optional[str]:
        """Build the destination path for a given project root."""
        if not parsed.is_complete():
            return None

        # ── DATE-BUCKETED MODE ──
        if parsed.matched_pattern == "date_bucketed":
            templates = self.rules["project_structure"]
            template = templates.get("date_bucketed", "{root}/{show}/reference/{date_bucket_path}")
            try:
                return template.format(
                    root=root.rstrip("/\\"),
                    show=parsed.show,
                    date_bucket_path=parsed.date_bucket_path,
                )
            except KeyError:
                return None

        # ── NORMAL MODE ──
        asset_info = self.asset_types.get(parsed.asset_type, {})
        asset_folder = asset_info.get("folder", parsed.asset_type)

        templates = self.rules["project_structure"]
        template = templates.get(structure_type, templates["sequence_based"])

        try:
            dest = template.format(
                root=root.rstrip("/\\"),
                show=parsed.show,
                episode=parsed.episode or "",
                seq=parsed.seq,
                shot=parsed.shot,
                asset_folder=asset_folder,
                version=parsed.version,
            )
            return dest
        except KeyError:
            return None
