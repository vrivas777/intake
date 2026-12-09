# Intake

A desktop app that watches an incoming folder and files every plate, image
sequence, camera roll and on-set photo into the right place in a VFX project, so
nobody sorts deliveries by hand.

![Intake after scanning an incoming folder: sequences, camera rolls and files routed to the project, unknown files held for review](docs/intake.png)

![Dry run: the folder tree, sizes and issues before anything moves](docs/dry-run.png)

Python and Qt (PyQt5), about 4,500 lines across 29 modules, none over 500 lines.
The engine (`intake.core`) has no Qt dependency and is tested on its own; the UI is
tested headless end to end.

## How it works

1. **Watch.** New files in the incoming folder are picked up live (watchdog), or an
   existing folder is scanned. Temporary and partial files are ignored until they
   finish copying.
2. **Group.** Frames are grouped into image sequences (`name.####.ext`,
   `name_####.ext`, `name####.ext`), even when they arrive out of order, and gaps
   are reported. Version and shot numbers (`_v001`, `SH020`) are never mistaken
   for frame numbers.
3. **Parse.** Names are matched against rules in a JSON file: studio naming
   (`SHOW_SQ010_SH020_plate_v001`, with or without an episode) and ARRI camera
   rolls (`A002C004` becomes sequence `SQ002`, shot `SH004`). Anything that does
   not match goes to a review list for a human to assign.
4. **Plan.** A dry run shows the full folder tree, total size and any file that
   would collide, before anything moves.
5. **Move.** Files go to their destination with the fastest safe method: an instant
   rename on the same volume, robocopy on Windows and NAS shares, or a regular
   copy, with parallel workers and overall progress. Name collisions never
   overwrite: the new file gets a timestamp suffix.
6. **Log.** Every ingest is recorded in SQLite and in a daily JSON file.

Three project layouts are supported: sequence-based, episodic, and date-bucketed.
The date mode reads the EXIF capture time from JPG, HEIC, TIFF and RAW photos
(ARW, CR2, NEF, DNG) and files them into one-hour folders, falling back to the
file time. Named profiles (root, layout, show code) switch projects in one click.

## Install and run

```bash
pip install -e .
intake            # or: python -m intake
```

Requires Python 3.10+. Rules, profiles and logs live in `~/.intake` (or the folder
in `INTAKE_HOME`), never inside the installed package. The naming rules are a
plain JSON file you can edit from the app (Rules > Open rules.json).

## Architecture

```
intake/
  core/        Qt-free engine: watcher, sequence detector, parser, organizer,
               dry-run planner, capture-date reader, SQLite/JSON logger
  gui/         main window assembled from focused mixins (header, panels,
               profiles, watching, ingest, session, theme), workers, dialogs
  profiles.py  saved project profiles
  paths.py     per-user data folder
  config/      default naming rules and example profiles
```

## Tests

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

The suite covers frame-number parsing (including names that must not be read as
frames), sequences arriving out of order, the naming rules and destinations for
every layout, capture-date buckets, moving, copying and collision handling, the
dry-run plan, and the ingest log. It also drives the real window headless: scan a
folder, then ingest a sequence and a single file into the project while an
unknown file stays behind for review.

## Author

Victor Rivas. See LICENSE.
