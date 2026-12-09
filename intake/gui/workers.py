"""Background threads that parse files and sequences and move them into place."""

import shutil
from pathlib import Path

from PyQt5.QtCore import QThread, pyqtSignal

from intake.core.organizer import IngestResult, Organizer
from intake.core.parser import FileParser
from intake.core.sequence_detector import SequenceInfo


#  Worker that parses a single file
class ParseWorker(QThread):
    file_ready = pyqtSignal(object)  # ParsedFile

    def __init__(self, filepath: str, parser: FileParser):
        super().__init__()
        self.filepath = filepath
        self.parser = parser

    def run(self):
        parsed = self.parser.parse(self.filepath)
        self.file_ready.emit(parsed)


#  Worker that parses a whole sequence
class SeqParseWorker(QThread):
    seq_ready = pyqtSignal(object)  # ParsedFile (is_sequence=True)

    def __init__(self, seq_info: SequenceInfo, parser: FileParser):
        super().__init__()
        self.seq_info = seq_info
        self.parser = parser

    def run(self):
        parsed = self.parser.parse_sequence(self.seq_info)
        self.seq_ready.emit(parsed)


#  Worker that moves files in the background
class IngestWorker(QThread):
    progress = pyqtSignal(int, int)  # current, total
    # Not named "finished": that would shadow QThread's own finished() signal.
    result_ready = pyqtSignal(object)  # IngestResult
    log_msg = pyqtSignal(str)

    def __init__(self, row, organizer: Organizer, copy: bool = False):
        super().__init__()
        self.row = row
        self.organizer = organizer
        self.copy = copy

    def run(self):
        row = self.row
        parsed = row.parsed

        if parsed.is_sequence:
            # Move frame by frame with progress
            dest_dir = Path(row.dest_path)
            if not self.organizer.dry_run:
                dest_dir.mkdir(parents=True, exist_ok=True)

            total = len(parsed.frame_paths)
            errors = []

            for i, frame_path in enumerate(parsed.frame_paths):
                src = Path(frame_path)
                dest = dest_dir / src.name
                self.progress.emit(i + 1, total)
                try:
                    if not self.organizer.dry_run:
                        if self.copy:
                            shutil.copy2(str(src), str(dest))
                        else:
                            shutil.move(str(src), str(dest))
                except OSError as e:
                    errors.append(str(e))

            if errors:
                result = IngestResult(parsed, False, destination=str(dest_dir), error="\n".join(errors[:3]))
            else:
                result = IngestResult(parsed, True, destination=str(dest_dir))
        else:
            result = self.organizer.ingest(parsed, row.dest_path, copy=self.copy)

        self.result_ready.emit(result)
