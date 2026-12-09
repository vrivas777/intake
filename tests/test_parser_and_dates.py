"""Naming rules, destinations and capture-date buckets."""

import os
from datetime import datetime

import pytest

from intake.core.date_extractor import CaptureDate, get_capture_date
from intake.core.parser import FileParser

from .conftest import touch


@pytest.fixture()
def parser():
    return FileParser()


def test_standard_name(parser):
    parsed = parser.parse("/in/ABC_SQ010_SH020_plate_v001.exr")
    assert (parsed.show, parsed.seq, parsed.shot, parsed.asset_type, parsed.version) == (
        "ABC",
        "SQ010",
        "SH020",
        "plate",
        "001",
    )
    assert not parsed.needs_review
    dest = parser.build_destination(parsed, "/proj")
    assert dest.replace("\\", "/") == "/proj/ABC/sequences/SQ010/SH020/plates/main/v001/"


def test_episodic_name(parser):
    parsed = parser.parse("/in/ABC_EP01_SQ010_SH020_plate_v003.exr")
    assert parsed.episode == "EP01"
    dest = parser.build_destination(parsed, "/proj", "episodic")
    assert dest.replace("\\", "/") == "/proj/ABC/episodes/EP01/SQ010/SH020/plates/main/v003/"


def test_arri_roll_needs_a_show_from_the_profile(parser):
    parsed = parser.parse("/in/A002C004_210523_RNDK.mxf")
    assert (parsed.seq, parsed.shot) == ("SQ002", "SH004")
    assert parsed.needs_review

    parser.set_active_show("abc")
    parsed = parser.parse("/in/A002C004_210523_RNDK.mxf")
    assert parsed.show == "ABC" and not parsed.needs_review


def test_unknown_name_goes_to_review(parser):
    parsed = parser.parse("/in/shot_010_plate_final_APPROVED.mov")
    assert parsed.needs_review
    assert parser.build_destination(parsed, "/proj") is None


@pytest.mark.parametrize(
    ("hour", "bucket"),
    [(0, "12AM-1AM"), (11, "11AM-12PM"), (12, "12PM-1PM"), (13, "1PM-2PM"), (23, "11PM-12AM")],
)
def test_hour_buckets(hour, bucket):
    assert CaptureDate(datetime(2026, 5, 24, hour, 30), "mtime").hour_bucket == bucket


def test_date_bucketed_mode_uses_file_time(parser, tmp_path):
    photo = touch(tmp_path / "IMG_0283.JPG")
    stamp = datetime(2026, 5, 21, 19, 15).timestamp()
    os.utime(photo, (stamp, stamp))
    assert get_capture_date(photo).bucket_path == "2026-05-21/7PM-8PM"

    parser.set_active_show("ABC")
    parser.set_structure_mode("date_bucketed")
    parsed = parser.parse(str(photo))
    dest = parser.build_destination(parsed, "/proj")
    assert dest.replace("\\", "/").rstrip("/") == "/proj/ABC/ref/client/2026-05-21/7PM-8PM"


@pytest.mark.parametrize(
    ("asset", "folder"), [("comp", "renders/comp"), ("roto", "renders/roto"), ("cg", "renders/cg")]
)
def test_vfx_department_types_have_a_home(parser, asset, folder):
    parsed = parser.parse(f"/in/ABC_SQ010_SH020_{asset}_v012.exr")
    assert not parsed.needs_review
    dest = parser.build_destination(parsed, "/proj").replace("\\", "/")
    assert dest == f"/proj/ABC/sequences/SQ010/SH020/{folder}/v012/"
