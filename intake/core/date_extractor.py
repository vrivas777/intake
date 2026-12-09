"""
date_extractor.py
=================
Extracts a file's capture date/time, in this order of priority:

  1. EXIF DateTimeOriginal   (real camera - iPhone, Sony, Canon, etc.)
  2. EXIF DateTimeDigitized  (when DateTimeOriginal is missing)
  3. filesystem mtime        (universal fallback)

Supports JPG, HEIC, TIFF and RAW (ARW, CR2, NEF, DNG) via exifread.
Self-contained: if exifread is not installed, it falls back to mtime without breaking.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

# Optional import - the module works even if exifread is not installed
try:
    import exifread  # type: ignore

    EXIFREAD_AVAILABLE = True
except ImportError:
    EXIFREAD_AVAILABLE = False


# Extensions where it makes sense to look for EXIF
EXIF_EXTENSIONS = {
    # Standard
    ".jpg",
    ".jpeg",
    ".tiff",
    ".tif",
    ".heic",
    ".heif",
    # Camera RAW
    ".arw",  # Sony
    ".cr2",
    ".cr3",  # Canon
    ".nef",  # Nikon
    ".dng",  # Adobe / iPhone ProRAW
    ".raf",  # Fujifilm
    ".orf",  # Olympus
    ".rw2",  # Panasonic
}


@dataclass
class CaptureDate:
    """Result of the date extraction."""

    dt: datetime
    source: str  # "exif_original", "exif_digitized", "exif_modified", "mtime"

    @property
    def is_exif(self) -> bool:
        return self.source.startswith("exif")

    @property
    def date_str(self) -> str:
        """YYYY-MM-DD"""
        return self.dt.strftime("%Y-%m-%d")

    @property
    def hour_bucket(self) -> str:
        """
        One-hour bucket in 12-hour format with AM/PM.
        Examples:
          00:30 → "12AM-1AM"
          11:45 → "11AM-12PM"
          12:00 → "12PM-1PM"
          13:20 → "1PM-2PM"
          23:55 → "11PM-12AM"
        """
        h = self.dt.hour
        start = _hour_12_label(h)
        end = _hour_12_label((h + 1) % 24)
        return f"{start}-{end}"

    @property
    def bucket_path(self) -> str:
        """Relative path: '2026-05-24/2PM-3PM'"""
        return f"{self.date_str}/{self.hour_bucket}"


def _hour_12_label(h24: int) -> str:
    """
    Convert a 24-hour hour into a 12-hour AM/PM label.
      0  → "12AM"
      1  → "1AM"
      11 → "11AM"
      12 → "12PM"
      13 → "1PM"
      23 → "11PM"
    """
    if h24 == 0:
        return "12AM"
    if h24 == 12:
        return "12PM"
    if h24 < 12:
        return f"{h24}AM"
    return f"{h24 - 12}PM"


# ── EXIF reading ──────────────────────────────────────────────────────────

# EXIF tags come in the format "YYYY:MM:DD HH:MM:SS"
_EXIF_DATE_FMT = "%Y:%m:%d %H:%M:%S"

# Tags in order of preference
_EXIF_TAGS_PREFERRED = [
    ("EXIF DateTimeOriginal", "exif_original"),
    ("EXIF DateTimeDigitized", "exif_digitized"),
    ("Image DateTime", "exif_modified"),
]


def _read_exif_datetime(filepath: Path) -> Optional[CaptureDate]:
    """Read EXIF and return the most reliable date available. None on failure."""
    if not EXIFREAD_AVAILABLE:
        return None

    ext = filepath.suffix.lower()
    if ext not in EXIF_EXTENSIONS:
        return None

    try:
        with open(filepath, "rb") as f:
            # details=False is much faster - no thumbnails or makernotes needed
            tags = exifread.process_file(f, details=False, stop_tag="EXIF DateTimeDigitized")
    except (OSError, PermissionError):
        return None

    if not tags:
        return None

    for tag_name, source_label in _EXIF_TAGS_PREFERRED:
        if tag_name in tags:
            raw = str(tags[tag_name]).strip()
            try:
                dt = datetime.strptime(raw, _EXIF_DATE_FMT)
                return CaptureDate(dt=dt, source=source_label)
            except ValueError:
                # Some cameras write a non-standard format - move on to the next tag
                continue

    return None


def _read_mtime(filepath: Path) -> CaptureDate:
    """Fallback: the file's mtime."""
    try:
        ts = filepath.stat().st_mtime
        return CaptureDate(dt=datetime.fromtimestamp(ts), source="mtime")
    except OSError:
        # Last resort: the current date (should never happen, but never crash)
        return CaptureDate(dt=datetime.now(), source="mtime")


# ── Public API ────────────────────────────────────────────────────────────


def get_capture_date(filepath) -> CaptureDate:
    """
    Public API. Always returns a CaptureDate (never None).

    Priority:
      1. EXIF DateTimeOriginal
      2. EXIF DateTimeDigitized
      3. filesystem mtime
    """
    p = Path(filepath)

    exif = _read_exif_datetime(p)
    if exif is not None:
        return exif

    return _read_mtime(p)
