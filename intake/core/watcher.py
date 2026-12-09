import threading
from pathlib import Path
from typing import Callable, Optional

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

# Folders always skipped in recursive scans (avoids system noise and endless
# loops if you accidentally point at your own output folder)
IGNORED_FOLDERS = {
    ".DS_Store",
    "__MACOSX",
    "$RECYCLE.BIN",
    "System Volume Information",
    "Thumbs.db",
    "__pycache__",
    ".git",
    ".svn",
    "node_modules",
}

# Temporary/partial file extensions to ignore
IGNORED_EXTENSIONS = {".tmp", ".part", ".crdownload", ".download", ".ds_store"}


class _IncomingHandler(FileSystemEventHandler):
    """Internal watchdog handler - calls the callback when new files appear."""

    SETTLE_DELAY = 1.5  # seconds - wait for the file to finish copying

    def __init__(self, callback: Callable[[str], None], ignore_extensions: list[str] = None):
        super().__init__()
        self.callback = callback
        self.ignore = set(ignore_extensions or IGNORED_EXTENSIONS)
        self._pending: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()

    def on_created(self, event):
        if event.is_directory:
            return
        self._schedule(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        # When a file is moved into the folder (drag and drop on Windows)
        self._schedule(event.dest_path)

    def _schedule(self, path: str):
        p = Path(path)
        ext = p.suffix.lower()
        if ext in self.ignore:
            return

        # Skip if inside an ignored folder (e.g. __pycache__, .git)
        if any(part in IGNORED_FOLDERS for part in p.parts):
            return

        with self._lock:
            # Cancel the previous timer for the same path (avoid duplicates)
            if path in self._pending:
                self._pending[path].cancel()
            t = threading.Timer(self.SETTLE_DELAY, self._fire, args=[path])
            self._pending[path] = t
            t.start()

    def _fire(self, path: str):
        with self._lock:
            self._pending.pop(path, None)
        # Check the file really exists and has a size
        p = Path(path)
        if p.exists() and p.stat().st_size > 0:
            self.callback(path)


class FolderWatcher:
    """
    Watches a folder (and subfolders) and calls on_file_detected(path)
    for every new file.
    Thread-safe. Can be started/stopped at any time.
    """

    def __init__(self, watch_folder: str, on_file_detected: Callable[[str], None], recursive: bool = True):
        self.watch_folder = str(watch_folder)
        self.on_file_detected = on_file_detected
        self.recursive = recursive
        self._observer: Optional[Observer] = None
        self._running = False

    def start(self):
        if self._running:
            return
        Path(self.watch_folder).mkdir(parents=True, exist_ok=True)
        handler = _IncomingHandler(callback=self.on_file_detected)
        self._observer = Observer()
        self._observer.schedule(handler, self.watch_folder, recursive=self.recursive)
        self._observer.start()
        self._running = True

    def stop(self):
        if self._observer and self._running:
            self._observer.stop()
            self._observer.join()
            self._running = False

    def is_running(self) -> bool:
        return self._running

    def scan_existing(self) -> list[str]:
        """
        Return files already in the folder (recursively).
        Does not fire the callback - the GUI processes them separately.

        Skips hidden/system folders (__pycache__, .git, $RECYCLE.BIN, etc.)
        so filesystem junk is never processed.
        """
        folder = Path(self.watch_folder)
        if not folder.exists():
            return []

        results = []
        # rglob("*") = recursive search through every subfolder
        for f in folder.rglob("*"):
            if not f.is_file():
                continue
            # Skip temporary / partial files
            if f.suffix.lower() in IGNORED_EXTENSIONS:
                continue
            # Skip if inside an ignored folder
            if any(part in IGNORED_FOLDERS for part in f.parts):
                continue
            results.append(str(f))
        return results
