#!/usr/bin/env python3
"""Open a .mixtape file the way SPEC.md says a reader must.

    python3 tools/mixtape_check.py old-april.mixtape
    python3 tools/mixtape_check.py --samples

Uses the standard library only, so it can be read as an example reader. With
--samples it checks every file listed in samples/index.json, and also checks
the valid ones against the JSON Schema if the jsonschema package is installed.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

SUPPORTED_VERSION = 1
MAX_TEXT_BYTES = 1024 * 1024
MODES = ("vinyl", "cassette", "cd")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
DATE = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])")
ROOT = Path(__file__).resolve().parent.parent


class Refused(Exception):
    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def is_safe_path(path):
    if not path or "\\" in path or path[1:2] == ":":
        return False
    return all(part not in ("", ".", "..") for part in path.split("/"))


def field(obj, name, kind, required=True):
    value = obj.get(name)
    if value is None:
        if required:
            raise Refused("manifest_invalid", f"{name} is missing")
        return None
    # bool is a kind of int in Python, but not in JSON
    if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
        raise Refused("manifest_invalid", f"{name} has the wrong type")
    return value


def path_field(obj, name, required=True):
    path = field(obj, name, str, required)
    if path is not None and not is_safe_path(path):
        raise Refused("unsafe_path", path)
    return path


def fallback_id(created, title):
    slug = re.sub(r"\s+", "-", title.lower())
    return f"{created}-{re.sub(r'[^a-z0-9-]', '', slug)}"


def read_text(archive, name):
    with archive.open(name) as entry:
        data = entry.read(MAX_TEXT_BYTES + 1)
    if len(data) > MAX_TEXT_BYTES:
        raise Refused("manifest_invalid", f"{name} is too large")
    return data.decode("utf-8")


def open_tape(source):
    """Return what a player needs to know about a tape, or raise Refused."""
    try:
        archive = zipfile.ZipFile(source)
    except (zipfile.BadZipFile, OSError) as error:
        raise Refused("not_an_archive", str(error))

    with archive:
        names = {info.filename for info in archive.infolist() if not info.is_dir()}
        if "manifest.json" not in names:
            raise Refused("manifest_missing")
        try:
            manifest = json.loads(read_text(archive, "manifest.json"))
        except ValueError as error:
            raise Refused("manifest_invalid", str(error))
        if not isinstance(manifest, dict):
            raise Refused("manifest_invalid", "not a JSON object")

        if manifest.get("format") != "mixtape":
            raise Refused("wrong_format", repr(manifest.get("format")))
        version = field(manifest, "version", int)
        if version > SUPPORTED_VERSION:
            raise Refused("unsupported_version", str(version))
        if version < 1:
            raise Refused("manifest_invalid", "version is below 1")

        title = field(manifest, "title", str)
        if not title:
            raise Refused("manifest_invalid", "title is empty")
        field(manifest, "creator", str)
        created = field(manifest, "created", str)
        if not DATE.fullmatch(created):
            raise Refused("manifest_invalid", "created is not a YYYY-MM-DD date")
        tape_id = field(manifest, "id", str, required=False)
        if tape_id is not None and not ID.fullmatch(tape_id):
            raise Refused("manifest_invalid", "id has characters that are not allowed")

        cover = path_field(manifest, "cover")
        if cover not in names:
            raise Refused("cover_missing", cover)

        tracks = field(manifest, "tracks", list)
        if not tracks:
            raise Refused("no_tracks")
        track_notes = []
        for track in tracks:
            if not isinstance(track, dict):
                raise Refused("manifest_invalid", "a track is not a JSON object")
            for name in ("title", "artist"):
                field(track, name, str)
            if field(track, "duration_seconds", (int, float)) < 0:
                raise Refused("manifest_invalid", "duration_seconds is negative")
            file = path_field(track, "file")
            if file not in names:
                raise Refused("track_missing", file)
            field(track, "no_skip", bool, required=False)
            notes = path_field(track, "notes", required=False)
            track_notes.append(read_text(archive, notes) if notes in names else None)

        notes = path_field(manifest, "notes", required=False)
        if notes is None:
            notes = "notes/mixtape.md"
        mode = manifest.get("playback_mode")
        return {
            "id": tape_id or fallback_id(created, title),
            "title": title,
            "mode": mode if mode in MODES else "cassette",
            "no_skip": bool(field(manifest, "no_skip", bool, required=False)),
            "tracks": len(tracks),
            "notes": read_text(archive, notes) if notes in names else None,
            "track_notes": track_notes,
        }


def check_samples():
    index = json.loads((ROOT / "samples/index.json").read_text("utf-8"))
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schema/manifest.schema.json").read_text("utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
    except ImportError:
        validator = None
        print("jsonschema is not installed, so the schema is not checked\n")

    failures = 0
    for sample in index["samples"]:
        path = ROOT / "samples" / sample["file"]
        problems = []
        try:
            tape = open_tape(path)
            if "refuse" in sample:
                problems.append(f"opened, expected {sample['refuse']}")
            for key, expected in sample.get("expect", {}).items():
                if tape[key] != expected:
                    problems.append(f"{key} is {tape[key]!r}, expected {expected!r}")
        except Refused as refusal:
            if refusal.code != sample.get("refuse"):
                problems.append(f"refused with {refusal}")
        if validator and "schema" in sample:
            with zipfile.ZipFile(path) as archive:
                manifest = json.loads(archive.read("manifest.json"))
            if validator.is_valid(manifest) != sample["schema"]:
                problems.append(f"schema result is not {sample['schema']}")
        failures += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {sample['file']}", *problems, sep="  ")
    print(f"\n{len(index['samples']) - failures} of {len(index['samples'])} as expected")
    return failures


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    if sys.argv[1] == "--samples":
        sys.exit(1 if check_samples() else 0)
    try:
        print(json.dumps(open_tape(sys.argv[1]), indent=2, ensure_ascii=False))
    except Refused as refusal:
        sys.exit(f"refused, {refusal}")
