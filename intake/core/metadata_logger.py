import getpass
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..paths import log_dir
from .organizer import IngestResult


class MetadataLogger:
    def __init__(self, db_path: Optional[str] = None, json_dir: Optional[str] = None):
        self.log_dir = Path(json_dir) if json_dir else log_dir()
        self.db_path = db_path or str(self.log_dir / "ingest_log.db")
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ingest_log (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp   TEXT NOT NULL,
                    show        TEXT,
                    episode     TEXT,
                    seq         TEXT,
                    shot        TEXT,
                    asset_type  TEXT,
                    version     TEXT,
                    filename    TEXT,
                    extension   TEXT,
                    file_category TEXT,
                    source_path TEXT,
                    dest_path   TEXT,
                    status      TEXT,
                    error       TEXT,
                    user        TEXT,
                    pattern     TEXT,
                    needs_review INTEGER DEFAULT 0,
                    review_reason TEXT
                )
            """)
            conn.commit()

    def log(self, result: IngestResult, user: Optional[str] = None):
        """Record an ingest result in the database and the JSON log."""
        p = result.parsed
        ts = result.timestamp
        usr = user or self._get_user()

        status = "success" if result.success else "error"
        if p.needs_review and not result.success:
            status = "review"

        row = {
            "timestamp": ts,
            "show": p.show,
            "episode": p.episode,
            "seq": p.seq,
            "shot": p.shot,
            "asset_type": p.asset_type,
            "version": p.version,
            "filename": p.filename,
            "extension": p.extension,
            "file_category": p.file_category,
            "source_path": p.original_path,
            "dest_path": result.destination,
            "status": status,
            "error": result.error,
            "user": usr,
            "pattern": p.matched_pattern,
            "needs_review": int(p.needs_review),
            "review_reason": p.review_reason,
        }

        # SQLite
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO ingest_log
                (timestamp, show, episode, seq, shot, asset_type, version,
                 filename, extension, file_category, source_path, dest_path,
                 status, error, user, pattern, needs_review, review_reason)
                VALUES
                (:timestamp, :show, :episode, :seq, :shot, :asset_type, :version,
                 :filename, :extension, :file_category, :source_path, :dest_path,
                 :status, :error, :user, :pattern, :needs_review, :review_reason)
            """,
                row,
            )
            conn.commit()

        # Daily JSON sidecar
        today = datetime.now().strftime("%Y%m%d")
        json_log = self.log_dir / f"ingest_{today}.json"
        entries = []
        if json_log.exists():
            try:
                with open(json_log) as f:
                    entries = json.load(f)
            except Exception:
                entries = []
        entries.append(row)
        with open(json_log, "w") as f:
            json.dump(entries, f, indent=2)

    def get_recent(self, limit: int = 200) -> list[dict]:
        """Return the last N records."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM ingest_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_pending_review(self) -> list[dict]:
        """Records that need manual review."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM ingest_log WHERE needs_review=1 AND status != 'success' ORDER BY id DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def mark_resolved(self, log_id: int, dest_path: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE ingest_log SET status='success', dest_path=?, needs_review=0 WHERE id=?",
                (dest_path, log_id),
            )
            conn.commit()

    def _get_user(self) -> str:
        try:
            return getpass.getuser()
        except Exception:
            return "unknown"
