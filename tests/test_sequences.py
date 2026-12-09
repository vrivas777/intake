"""Frame-number parsing and sequence grouping."""

import pytest

from intake.core.sequence_detector import SequenceDetector, SequenceInfo, parse_frame_number


@pytest.mark.parametrize(
    ("name", "base", "frame"),
    [
        ("ABC_SQ010_SH020_plate_v001.1001.exr", "ABC_SQ010_SH020_plate_v001", 1001),
        ("render_0001.exr", "render", 1),
        ("plate1001.dpx", "plate", 1001),
        ("shot010_comp_v012_1001.exr", "shot010_comp_v012", 1001),
    ],
)
def test_frame_numbers_are_found(name, base, frame):
    got_base, got_frame, _, _ = parse_frame_number(name)
    assert (got_base, got_frame) == (base, frame)


@pytest.mark.parametrize(
    "name",
    [
        "ABC_SQ010_SH020_plate_v001.exr",  # version number, not a frame
        "ABC_SQ010_SH020.exr",  # shot number, not a frame
        "ABC_SQ010_SH_020.exr",
        "ABC_EP101.png",
    ],
)
def test_name_tokens_are_not_frames(name):
    assert parse_frame_number(name)[1] is None


def test_frames_arriving_out_of_order_keep_their_paths():
    seq = SequenceInfo(base_name="plate", extension=".exr", folder="/in", separator=".")
    for frame in (1003, 1001, 1004, 1002):
        seq.add_frame(frame, f"/in/plate.{frame}.exr")
    assert seq.frames == [1001, 1002, 1003, 1004]
    assert all(
        path.endswith(f".{frame}.exr") for frame, path in zip(seq.frames, seq.frame_paths, strict=True)
    )


def test_missing_frames_are_reported():
    seq = SequenceInfo(base_name="plate", extension=".exr", folder="/in", separator=".")
    for frame in (1001, 1002, 1005):
        seq.add_frame(frame, f"/in/plate.{frame}.exr")
    assert seq.missing_frames == [1003, 1004]


def test_detector_groups_frames_and_singles():
    sequences, singles = [], []
    detector = SequenceDetector(
        on_sequence_ready=sequences.append, on_single_file=singles.append, settle_time=60
    )
    for frame in range(1001, 1006):
        detector.add_file(f"/in/ABC_SQ010_SH020_plate_v001.{frame}.exr")
    detector.add_file("/in/ABC_SQ010_SH020_plate_v001.exr")
    detector.add_file("/in/notes.pdf")
    detector.flush_all()
    assert len(sequences) == 1 and sequences[0].frames == list(range(1001, 1006))
    assert sorted(singles) == ["/in/ABC_SQ010_SH020_plate_v001.exr", "/in/notes.pdf"]
