#!/usr/bin/env python3
"""Rebuild every file in samples/. Needs ffmpeg with libmp3lame.

    python3 tools/build_samples.py

The audio is short generated tones and the covers are flat colour, so nothing
in the samples belongs to anyone else.
"""
import copy
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
SONGS = [
    ("Harbour Lights", "The Late Ferry", 262),
    ("Paper Lanterns", "Mina Voss", 330),
    ("The Long Way Round", "Northern Arcade", 392),
]


def ffmpeg(*args):
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / args[-1]
        subprocess.run(["ffmpeg", "-v", "error", *args[:-1], "-map_metadata", "-1", "-bitexact", str(out)], check=True)
        return out.read_bytes()


def tone(hz):
    return ffmpeg("-f", "lavfi", "-i", f"sine=frequency={hz}:duration=3", "-af", "volume=0.5,afade=out:st=2.5:d=0.5",
                  "-c:a", "libmp3lame", "-b:a", "64k", "tone.mp3")


def cover(colour, name):
    return ffmpeg("-f", "lavfi", "-i", f"color=c={colour}:s=300x300", "-frames:v", "1", name)


AUDIO = [tone(hz) for _, _, hz in SONGS]
JPG = cover("0x305a7a", "cover.jpg")
PNG = cover("0xc87040", "cover.png")


def base(title="Old April", count=3, **extra):
    """A plain, correct tape: (manifest, files)."""
    manifest = {"format": "mixtape", "version": 1, "title": title, "creator": "Sample", "created": "2026-04-24",
                "cover": "cover.jpg", **extra, "tracks": []}
    files = {"cover.jpg": JPG}
    for i in range(count):
        song, artist, _ = SONGS[i % len(SONGS)]
        path = f"tracks/{i + 1:02d} - {artist} - {song}.mp3"
        files[path] = AUDIO[i % len(AUDIO)]
        manifest["tracks"].append({"file": path, "title": song, "artist": artist, "duration_seconds": 3})
    return manifest, files


def write(name, manifest, files, deflate=False):
    path = SAMPLES / name
    path.parent.mkdir(parents=True, exist_ok=True)
    text = manifest if isinstance(manifest, (str, type(None))) else json.dumps(manifest, indent=2, ensure_ascii=False)
    with zipfile.ZipFile(path, "w") as archive:
        for entry, data in [*files.items(), *([("manifest.json", text.encode())] if text is not None else [])]:
            info = zipfile.ZipInfo(entry, (2026, 4, 24, 0, 0, 0))  # fixed date, so rebuilding changes nothing
            info.external_attr = 0o644 << 16
            packed = deflate or entry.endswith((".json", ".md"))
            info.compress_type = zipfile.ZIP_DEFLATED if packed else zipfile.ZIP_STORED
            archive.writestr(info, data)


index = []


def valid(name, about, manifest, files, schema=True, deflate=False, **expect):
    write(f"valid/{name}.mixtape", manifest, files, deflate)
    index.append({"file": f"valid/{name}.mixtape", "about": about, "schema": schema, "expect": expect})


def invalid(name, about, code, manifest, files, **extra):
    write(f"invalid/{name}.mixtape", manifest, files)
    index.append({"file": f"invalid/{name}.mixtape", "about": about, "refuse": code, **extra})


# ---- tapes a reader must open -------------------------------------------------

m, f = base(count=1)
valid("minimal", "Only the required fields", m, f, id="2026-04-24-old-april", mode="cassette", tracks=1, notes=None)

m, f = base(id="7c1f0a52-3a0e-4f0e-9d53-5b1f6f0f2a11", description="For the drive home.", notes="notes/mixtape.md",
            playback_mode="cassette")
f["notes/mixtape.md"] = "Play it *loud*, and all the way through.\n".encode()
f["notes/01.md"] = "The first song we danced to.\n".encode()
m["tracks"][0].update(album="Low Water", notes="notes/01.md")
valid("everything", "Every optional field, with tape and track notes", m, f, id=m["id"], tracks=3,
      notes="Play it *loud*, and all the way through.\n", track_notes=["The first song we danced to.\n", None, None])

m, f = base()
f["notes/mixtape.md"] = "Written before the notes field existed.\n".encode()
valid("older-notes", "Liner notes in notes/mixtape.md with no notes field", m, f,
      notes="Written before the notes field existed.\n")

m, f = base(playback_mode="vinyl")
valid("vinyl", "Vinyl mode", m, f, mode="vinyl")

m, f = base(playback_mode="cd", no_skip=True)
valid("cd-no-skip", "CD mode with skipping turned off for the whole tape", m, f, mode="cd", no_skip=True)

m, f = base(playback_mode="cd")
m["tracks"][1]["no_skip"] = True
valid("cd-no-skip-track", "CD mode with skipping turned off for track 2 only", m, f, mode="cd", no_skip=False)

m, f = base(playback_mode="wax-cylinder")
valid("unknown-mode", "A playback mode this version does not define plays as a cassette", m, f, schema=False,
      mode="cassette")

m, f = base(mood="wistful")
m["tracks"][0]["bpm"] = 120
f["extras/readme.txt"] = b"Not mentioned in the manifest.\n"
valid("unknown-fields", "Unknown fields and an unlisted file are ignored", m, f, tracks=3)

m, f = base(notes="notes/lost.md")
valid("note-missing", "A note that is not in the archive is skipped", m, f, notes=None)

m, f = base(title="春のうた", count=1)
valid("non-latin-title", "The fallback identity of a title with no Latin letters is the date and a hyphen", m, f,
      id="2026-04-24-", title="春のうた")

m, f = base(count=15)
valid("fifteen-tracks", "There is no track limit", m, f, tracks=15)

m, f = base(count=1)
del f["cover.jpg"]
m["cover"], f["cover.png"] = "cover.png", PNG
valid("png-deflated", "A PNG cover, and every entry compressed", m, f, deflate=True, tracks=1)

# ---- files a reader must refuse -----------------------------------------------

(SAMPLES / "invalid").mkdir(parents=True, exist_ok=True)
(SAMPLES / "invalid/not-a-zip.mixtape").write_text("This is a text file.\n")
index.append({"file": "invalid/not-a-zip.mixtape", "about": "Not a ZIP archive", "refuse": "not_an_archive"})

m, f = base(count=1)
invalid("no-manifest", "No manifest.json", "manifest_missing", None, f)
invalid("bad-json", "The manifest is cut short", "manifest_invalid", json.dumps(m)[:-20], f)


def broken(name, about, code, change):
    manifest, files = copy.deepcopy(m), dict(f)
    change(manifest, files)
    invalid(name, about, code, manifest, files, schema=code in ("cover_missing", "track_missing"))


track = f"tracks/01 - {SONGS[0][1]} - {SONGS[0][0]}.mp3"
broken("wrong-format", "format is not mixtape", "wrong_format", lambda t, _: t.update(format="playlist"))
broken("future-version", "version 2", "unsupported_version", lambda t, _: t.update(version=2))
broken("no-title", "A required field is missing", "manifest_invalid", lambda t, _: t.pop("title"))
broken("no-tracks", "An empty track list", "no_tracks", lambda t, _: t.update(tracks=[]))
broken("no-cover", "The cover is not in the archive", "cover_missing", lambda _, e: e.pop("cover.jpg"))
broken("track-missing", "A track is not in the archive", "track_missing", lambda _, e: e.pop(track))


def hostile_track(path):
    def change(t, e):
        t["tracks"][0]["file"] = path
        e[path] = e.pop(track)
    return change


broken("path-parent", "A track path that climbs out of the folder", "unsafe_path", hostile_track("../../escape.mp3"))
broken("path-absolute", "An absolute track path", "unsafe_path", hostile_track("/tmp/escape.mp3"))
broken("path-backslash", "A track path with backslashes", "unsafe_path", hostile_track("..\\escape.mp3"))
broken("date-as-path", "created climbs out of the folder", "manifest_invalid", lambda t, _: t.update(created="../settings"))
broken("id-as-path", "id climbs out of the folder", "manifest_invalid", lambda t, _: t.update(id="../settings"))

(SAMPLES / "index.json").write_text(json.dumps({"version": 1, "samples": index}, indent=2, ensure_ascii=False) + "\n", "utf-8")
print(f"{len(index)} samples written")
