"""One row of the incoming table: a parsed file and its ingest state."""

from intake.core.parser import ParsedFile
from intake.gui.workers import IngestWorker


#  Row model
class IncomingRow:
    def __init__(self, parsed: ParsedFile):
        self.parsed = parsed
        self.status = "review" if parsed.needs_review else "auto"
        self.dest_path = ""
        self.ingested = False
        self.worker: IngestWorker = None
