"""Moving files into place, the dry-run plan and the ingest log."""

import json

from intake.core.dry_run import build_dry_run
from intake.core.metadata_logger import MetadataLogger
from intake.core.organizer import Organizer
from intake.core.parser import FileParser
from intake.gui.incoming import IncomingRow

from .conftest import touch


def parsed_file(tmp_path, name="ABC_SQ010_SH020_plate_v001.exr"):
    return FileParser().parse(str(touch(tmp_path / "incoming" / name)))


def test_move_and_conflict_rename(tmp_path):
    dest = tmp_path / "proj" / "v001"
    first = Organizer().ingest(parsed_file(tmp_path), str(dest))
    assert first.success and (dest / "ABC_SQ010_SH020_plate_v001.exr").exists()
    assert not (tmp_path / "incoming" / "ABC_SQ010_SH020_plate_v001.exr").exists()

    # Same name again: the original stays, the new one gets a timestamp suffix.
    second = Organizer().ingest(parsed_file(tmp_path), str(dest))
    assert second.success
    assert len(list(dest.iterdir())) == 2


def test_copy_keeps_the_original(tmp_path):
    result = Organizer().ingest(parsed_file(tmp_path), str(tmp_path / "proj"), copy=True)
    assert result.success
    assert (tmp_path / "incoming" / "ABC_SQ010_SH020_plate_v001.exr").exists()


def test_missing_source_is_an_error(tmp_path):
    parsed = parsed_file(tmp_path)
    (tmp_path / "incoming" / "ABC_SQ010_SH020_plate_v001.exr").unlink()
    result = Organizer().ingest(parsed, str(tmp_path / "proj"))
    assert not result.success and "not found" in result.error


def test_dry_run_reports_conflicts_without_moving(tmp_path):
    parsed = parsed_file(tmp_path)
    dest = tmp_path / "proj" / "v001"
    touch(dest / "ABC_SQ010_SH020_plate_v001.exr")
    row = IncomingRow(parsed)
    row.dest_path = str(dest)

    plan = build_dry_run([row])
    assert plan.conflict_count == 1
    assert plan.items[0].dest_exists
    assert (tmp_path / "incoming" / "ABC_SQ010_SH020_plate_v001.exr").exists()


def test_logger_writes_sqlite_and_json(tmp_path):
    logger = MetadataLogger(db_path=str(tmp_path / "log.db"), json_dir=str(tmp_path))
    result = Organizer().ingest(parsed_file(tmp_path), str(tmp_path / "proj"))
    logger.log(result, user="tester")
    recent = logger.get_recent(5)
    assert recent and recent[0]["show"] == "ABC" and recent[0]["status"] == "success"
    daily = list(tmp_path.glob("ingest_*.json"))
    assert daily and json.loads(daily[0].read_text())[0]["user"] == "tester"
