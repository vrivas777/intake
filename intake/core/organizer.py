import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

from .parser import ParsedFile


class IngestResult:
    def __init__(
        self,
        parsed: ParsedFile,
        success: bool,
        destination: Optional[str] = None,
        error: Optional[str] = None,
        method: Optional[str] = None,
    ):
        self.parsed = parsed
        self.success = success
        self.destination = destination
        self.error = error
        self.method = method  # "rename", "robocopy", "shutil", "copy"
        self.timestamp = datetime.now().isoformat()


def _is_same_device(src: Path, dst_dir: Path) -> bool:
    """
    True if src and dst are on the same device/volume.
    On Windows it compares the path root (C:/, //NAS/share/, etc.)
    On Linux/Mac it uses os.stat st_dev.
    """
    try:
        if platform.system() == "Windows":
            # Compare roots: //server/share vs //server/share
            src_root = str(src.anchor).lower().rstrip("\\/")
            dst_root = str(dst_dir.anchor).lower().rstrip("\\/")
            return src_root == dst_root
        else:
            return os.stat(src).st_dev == os.stat(dst_dir).st_dev
    except Exception:
        return False


def _robocopy_move(src: Path, dest_dir: Path) -> tuple[bool, str]:
    """
    Uses robocopy to move a file on Windows.
    /MOVE    - move (deletes the source)
    /Z       - restartable mode (in case the network drops)
    /W:1 /R:2 - wait 1s, retry twice
    /NP /NFL /NDL — minimal output, no console progress
    Returns (success, error_msg)
    """
    try:
        # CREATE_NO_WINDOW keeps a console from appearing on Windows
        flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        result = subprocess.run(
            [
                "robocopy",
                str(src.parent),
                str(dest_dir),
                src.name,
                "/MOVE",
                "/Z",
                "/W:1",
                "/R:2",
                "/NP",
                "/NFL",
                "/NDL",
            ],
            capture_output=True,
            timeout=300,
            creationflags=flags,
        )
        # Robocopy exit codes: 0=no copy, 1=OK, 2=extra, 3=mismatch, 4+=error
        if result.returncode <= 3:
            return True, ""
        return False, f"robocopy exit {result.returncode}: {result.stderr.decode(errors='ignore')[:200]}"
    except FileNotFoundError:
        return False, "robocopy not available"
    except subprocess.TimeoutExpired:
        return False, "robocopy timeout"
    except Exception as e:
        return False, str(e)


def _robocopy_copy(src: Path, dest_dir: Path) -> tuple[bool, str]:
    """Copy (no /MOVE) using robocopy."""
    try:
        flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        result = subprocess.run(
            [
                "robocopy",
                str(src.parent),
                str(dest_dir),
                src.name,
                "/Z",
                "/W:1",
                "/R:2",
                "/NP",
                "/NFL",
                "/NDL",
            ],
            capture_output=True,
            timeout=300,
            creationflags=flags,
        )
        if result.returncode <= 3:
            return True, ""
        return False, f"robocopy exit {result.returncode}"
    except FileNotFoundError:
        return False, "robocopy not available"
    except Exception as e:
        return False, str(e)


class Organizer:
    """
    Moves or copies files to the destination using the fastest strategy:

    1. os.rename()   - same device, no physical copy (instant)
    2. robocopy      - Windows + NAS, network optimized
    3. shutil        - universal fallback
    """

    ROBOCOPY_AVAILABLE: Optional[bool] = None  # cached

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run

    @classmethod
    def _has_robocopy(cls) -> bool:
        if cls.ROBOCOPY_AVAILABLE is None:
            cls.ROBOCOPY_AVAILABLE = platform.system() == "Windows" and shutil.which("robocopy") is not None
        return cls.ROBOCOPY_AVAILABLE

    def ingest(self, parsed: ParsedFile, destination_path: str, copy: bool = False) -> IngestResult:
        src = Path(parsed.original_path)
        if not src.exists():
            return IngestResult(parsed, False, error=f"File not found: {src}")

        dest_dir = Path(destination_path)
        dest_file = dest_dir / src.name

        if self.dry_run:
            return IngestResult(parsed, True, destination=str(dest_file), method="dry_run")

        try:
            dest_dir.mkdir(parents=True, exist_ok=True)

            # Resolve a name conflict
            if dest_file.exists():
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                dest_file = dest_dir / f"{src.stem}_{ts}{src.suffix}"

            method, ok, err = self._transfer(src, dest_file, dest_dir, copy)

            if ok:
                return IngestResult(parsed, True, destination=str(dest_file), method=method)
            return IngestResult(parsed, False, error=err, method=method)

        except PermissionError:
            return IngestResult(parsed, False, error="No permission to write to the destination")
        except OSError as e:
            return IngestResult(parsed, False, error=str(e))

    def _transfer(self, src: Path, dest_file: Path, dest_dir: Path, copy: bool) -> tuple[str, bool, str]:
        """
        Pick the fastest strategy and run it.
        Returns (method_name, success, error_msg).
        """

        # ── Strategy 1: rename (same device, no copy) ──
        if not copy and _is_same_device(src, dest_dir):
            try:
                src.rename(dest_file)
                return "rename", True, ""
            except OSError:
                pass  # Failed (cross-mount on NAS) -> next strategy

        # ── Strategy 2: robocopy (Windows + NAS) ──
        if self._has_robocopy():
            if copy:
                ok, err = _robocopy_copy(src, dest_dir)
                # If dest_file was renamed due to a conflict, robocopy used the original name
                # - that is acceptable
            else:
                ok, err = _robocopy_move(src, dest_dir)
            if ok:
                return "robocopy", True, ""
            # robocopy failed -> fall back to shutil

        # ── Strategy 3: shutil (universal fallback) ──
        try:
            if copy:
                shutil.copy2(str(src), str(dest_file))
            else:
                shutil.move(str(src), str(dest_file))
            return "shutil", True, ""
        except OSError as e:
            return "shutil", False, str(e)

    def ingest_sequence(
        self, frame_files: list, parsed: ParsedFile, destination_path: str, copy: bool = False
    ) -> IngestResult:
        dest_dir = Path(destination_path)
        if not self.dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)

        errors = []
        moved = []

        for frame_path in frame_files:
            src = Path(frame_path)
            if not src.exists():
                errors.append(f"Frame faltante: {src.name}")
                continue
            dest_file = dest_dir / src.name
            if self.dry_run:
                moved.append(str(dest_file))
                continue

            method, ok, err = self._transfer(src, dest_file, dest_dir, copy)
            if ok:
                moved.append(str(dest_file))
            else:
                errors.append(f"{src.name}: {err}")

        if errors:
            return IngestResult(parsed, False, destination=str(dest_dir), error="\n".join(errors[:5]))
        return IngestResult(parsed, True, destination=str(dest_dir), method="batch")

    def move_to_review(self, parsed: ParsedFile, review_folder: str) -> IngestResult:
        return self.ingest(parsed, review_folder, copy=False)
