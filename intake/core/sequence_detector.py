"""
SequenceDetector
================
Takes individual file paths (frames) and groups them by base name.
When a sequence stops receiving frames for SETTLE_TIME seconds, it is
emitted to the callback as complete.

Grouping logic
--------------
  ABC_SQ010_SH020_plate_v001.1001.exr  ─┐
  ABC_SQ010_SH020_plate_v001.1002.exr   ├─ base: "ABC_SQ010_SH020_plate_v001" + ext ".exr"
  ABC_SQ010_SH020_plate_v001.1100.exr  ─┘

  ABC_SQ010_SH020_plate_v001.exr        → single file (no frame number)

Detected frame patterns:
  name.####.ext       (standard EXR, Nuke)
  name_####.ext       (underscore variant)
  name####.ext        (no separator)
"""

import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

# Extensions that typically form sequences
SEQ_EXTENSIONS = {".exr", ".dpx", ".tiff", ".tif", ".jpg", ".jpeg", ".png"}

# Wait time after the last frame before the sequence is emitted as complete
SETTLE_TIME = 4.0  # seconds

# Regex that finds the frame number at the end of the stem
#   name.1001     → groups: base="name", frame="1001", sep="."
#   name_1001     → groups: base="name", frame="1001", sep="_"
#   name1001      → groups: base="name", frame="1001", sep=""
# A base that ends in one of these tokens means the digits after it belong to
# the name (v001, SH020, SQ010, EP101, SC12, TK3), not to a frame counter.
NAME_TOKEN_TAIL = re.compile(r"(?:^|[._-])(?:v|sh|sq|ep|sc|tk)$", re.IGNORECASE)

FRAME_PATTERN = re.compile(r"^(?P<base>.+?)(?P<sep>[._]?)(?P<frame>\d{3,8})$")


@dataclass
class SequenceInfo:
    """A complete or still-arriving image sequence."""

    base_name: str  # name without frame number or extension
    extension: str  # .exr, .dpx, etc.
    folder: str  # folder that holds the frames
    separator: str  # ".", "_" or ""

    frames: list[int] = field(default_factory=list)
    frame_paths: list[str] = field(default_factory=list)

    is_single: bool = False  # True for a single file with no frame number

    @property
    def frame_count(self) -> int:
        return len(self.frames)

    @property
    def first_frame(self) -> Optional[int]:
        return min(self.frames) if self.frames else None

    @property
    def last_frame(self) -> Optional[int]:
        return max(self.frames) if self.frames else None

    @property
    def frame_range(self) -> str:
        if not self.frames:
            return "—"
        if self.first_frame == self.last_frame:
            return str(self.first_frame)
        return f"{self.first_frame}-{self.last_frame}"

    @property
    def padding(self) -> int:
        """Detect the frame padding (e.g. 1001 -> 4 digits)."""
        if not self.frames:
            return 4
        return (
            len(str(self.frame_paths[0]).rsplit(self.separator, 1)[-1].split(".")[0]) if self.separator else 4
        )

    @property
    def pattern(self) -> str:
        """Return the sequence pattern, e.g. name.%04d.exr"""
        if self.is_single:
            return f"{self.base_name}{self.extension}"
        pad = len(str(self.last_frame)) if self.last_frame is not None else 4
        pad = max(pad, 4)
        return f"{self.base_name}{self.separator}%0{pad}d{self.extension}"

    @property
    def display_name(self) -> str:
        """Human-readable name for the GUI."""
        if self.is_single:
            return f"{self.base_name}{self.extension}"
        return f"{self.base_name}{self.separator}[{self.frame_range}]{self.extension}"

    @property
    def missing_frames(self) -> list[int]:
        """Frames missing from the range (gaps)."""
        if not self.frames or len(self.frames) < 2:
            return []
        full = set(range(self.first_frame, self.last_frame + 1))
        return sorted(full - set(self.frames))

    def add_frame(self, frame_num: int, path: str):
        if frame_num not in self.frames:
            # Keep frames and their paths paired while sorting: frames often
            # arrive out of order from network or parallel copies.
            paired = sorted(zip(self.frames + [frame_num], self.frame_paths + [path], strict=True))
            self.frames = [f for f, _ in paired]
            self.frame_paths = [p for _, p in paired]

    def key(self) -> str:
        return f"{self.folder}|{self.base_name}|{self.extension}"


def parse_frame_number(filepath: str) -> tuple[Optional[str], Optional[int], str, str]:
    """
    Given a path, return (base_name, frame_number, separator, extension).
    With no frame number, return (stem, None, "", extension).
    """
    path = Path(filepath)
    ext = path.suffix.lower()
    stem = path.stem

    # Strip a frame number embedded in the stem (name.1001)
    # First try a dot separator inside the stem
    dot_match = re.match(r"^(.+)\.(\d{3,8})$", stem)
    if dot_match:
        return dot_match.group(1), int(dot_match.group(2)), ".", ext

    # Try an underscore or no separator
    m = FRAME_PATTERN.match(stem)
    if m:
        base = m.group("base")
        frame = int(m.group("frame"))
        sep = m.group("sep")
        digits = m.group("frame")
        # Digits that close a version or shot token are part of the name, not a
        # frame counter: plate_v001, ABC_SQ010_SH020, ABC_SQ010_SH_020.
        if NAME_TOKEN_TAIL.search(base):
            return stem, None, "", ext
        # Without a separator only a padded counter (name1001) is trusted.
        if len(digits) >= 3 and (sep in (".", "_") or (len(digits) >= 4 and len(base) > 3)):
            return base, frame, sep, ext

    return stem, None, "", ext


class SequenceDetector:
    """
    Groups individual files into image sequences.
    Thread-safe. Designed to plug into FolderWatcher.

    Usage:
        detector = SequenceDetector(on_sequence_ready=callback)
        detector.add_file("/path/to/frame.1001.exr")
        detector.add_file("/path/to/frame.1002.exr")
        # After SETTLE_TIME with no new frames -> callback(seq_info)
    """

    def __init__(
        self,
        on_sequence_ready: Callable[[SequenceInfo], None],
        on_single_file: Callable[[str], None],
        settle_time: float = SETTLE_TIME,
    ):
        self.on_sequence_ready = on_sequence_ready
        self.on_single_file = on_single_file
        self.settle_time = settle_time

        self._sequences: dict[str, SequenceInfo] = {}
        self._timers: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()

    def add_file(self, filepath: str):
        """
        Entry point. Call once for every file the watcher detects.
        """
        path = Path(filepath)
        ext = path.suffix.lower()

        # Non-image files -> always a single file
        if ext not in SEQ_EXTENSIONS:
            self.on_single_file(filepath)
            return

        base_name, frame_num, sep, extension = parse_frame_number(filepath)
        folder = str(path.parent)

        if frame_num is None:
            # Image with no frame number -> single file
            self.on_single_file(filepath)
            return

        # It is a sequence frame
        seq_key = f"{folder}|{base_name}|{extension}"

        with self._lock:
            if seq_key not in self._sequences:
                self._sequences[seq_key] = SequenceInfo(
                    base_name=base_name,
                    extension=extension,
                    folder=folder,
                    separator=sep,
                )

            self._sequences[seq_key].add_frame(frame_num, filepath)

            # Reset the settle timer
            if seq_key in self._timers:
                self._timers[seq_key].cancel()

            t = threading.Timer(self.settle_time, self._settle, args=[seq_key])
            self._timers[seq_key] = t
            t.start()

    def _settle(self, seq_key: str):
        """Called when a sequence stops receiving frames."""
        with self._lock:
            seq = self._sequences.pop(seq_key, None)
            self._timers.pop(seq_key, None)

        if seq:
            self.on_sequence_ready(seq)

    def flush_all(self):
        """
        Force-emit every pending sequence.
        Useful when closing the app or scanning existing files.
        """
        with self._lock:
            keys = list(self._sequences.keys())
            for k in keys:
                if k in self._timers:
                    self._timers[k].cancel()
                    del self._timers[k]

        for key in keys:
            with self._lock:
                seq = self._sequences.pop(key, None)
            if seq:
                self.on_sequence_ready(seq)

    def pending_count(self) -> int:
        with self._lock:
            return len(self._sequences)
