# The `.mixtape` format, version 1

**Status:** draft

A `.mixtape` file is a finished mixtape in one file: the songs, a cover, the running order and the notes that go with it. It is a ZIP archive with a JSON manifest, so any language with a ZIP library can read one.

**Writer** means software that makes a `.mixtape` file. **Reader** means software that opens one. **Must** marks a requirement, **should** a strong recommendation, and **may** an option.

## 1. The archive

```
old-april.mixtape
├── manifest.json
├── cover.jpg
├── tracks/
│   ├── 01 - The Late Ferry - Harbour Lights.mp3
│   └── 02 - Mina Voss - Paper Lanterns.mp3
└── notes/
    ├── mixtape.md
    └── 01.md
```

- The file must be a ZIP archive. The file extension is `.mixtape`.
- `manifest.json` must sit at the top level.
- Entries must be stored or compressed with DEFLATE. Audio should be stored, because MP3 is already compressed.
- Archives must not be encrypted, split, or use ZIP64.
- Entry names must be UTF-8 and unique.
- The folder names above are a convention. Readers must find files through the manifest, with one exception for liner notes (section 5).

**Media type:** `application/vnd.mixtape+zip`. It is not registered with IANA. Readers should also accept `application/x-mixtape`, `application/zip` and `application/octet-stream`, then confirm by reading the manifest.

## 2. The manifest

UTF-8 JSON, checked by [`schema/manifest.schema.json`](schema/manifest.schema.json).

```json
{
  "format": "mixtape",
  "version": 1,
  "id": "7c1f0a52-3a0e-4f0e-9d53-5b1f6f0f2a11",
  "title": "Old April",
  "creator": "Russell",
  "created": "2026-04-24",
  "description": "For the drive home.",
  "cover": "cover.jpg",
  "notes": "notes/mixtape.md",
  "playback_mode": "cassette",
  "tracks": [
    {
      "file": "tracks/01 - The Late Ferry - Harbour Lights.mp3",
      "title": "Harbour Lights",
      "artist": "The Late Ferry",
      "album": "Low Water",
      "duration_seconds": 214,
      "notes": "notes/01.md"
    }
  ]
}
```

### Tape fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `format` | string | yes | Always `"mixtape"` |
| `version` | integer | yes | Format version. `1` for this document |
| `id` | string | no | Identifies this tape. See section 4 |
| `title` | string | yes | Not empty |
| `creator` | string | yes | Who made the tape. May be empty |
| `created` | string | yes | Date made, as `YYYY-MM-DD` |
| `description` | string | no | One or two lines of plain text |
| `cover` | path | yes | JPEG or PNG. Should be no larger than 3000 × 3000 pixels |
| `notes` | path | no | Liner notes for the whole tape. See section 5 |
| `playback_mode` | string | no | `"vinyl"`, `"cassette"` or `"cd"`. Default `"cassette"` |
| `no_skip` | boolean | no | Default `false`. See section 3 |
| `no_shuffle` | boolean | no | Default `false`. Reserved for readers that offer shuffle, which must not shuffle the tape when it is `true` |
| `tracks` | array | yes | At least one track, in running order. There is no upper limit |

### Track fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `file` | path | yes | An MP3 file |
| `title` | string | yes | |
| `artist` | string | yes | |
| `album` | string | no | |
| `duration_seconds` | number | yes | Zero or more. An estimate for display before the audio loads. Readers should use the real length once they know it |
| `notes` | path | no | Notes for this track. See section 5 |
| `no_skip` | boolean | no | Default `false`. See section 3 |

Writers should leave optional fields out rather than write `null` or a default value.

### Paths

A path names an entry inside the archive. It must be relative, use `/` as the separator, and contain no empty, `.` or `..` segment, no backslash, and no drive letter such as `C:`. Matching is exact, including case.

## 3. Playback

The playback mode is the creator's choice of how the tape should be heard. A reader offers only these controls:

| Mode | Controls |
|---|---|
| `vinyl` | Play, stop. Stop returns to the start of the first track |
| `cassette` | Play, pause, rewind, fast-forward |
| `cd` | Play, pause, rewind, fast-forward, previous track, next track |

- `no_skip` turns off previous and next, and any other way of jumping to a track. On the tape it applies throughout. On a track it applies while that track is playing. Rewind and fast-forward still work.
- Rewind and fast-forward cross from one track to the next.
- A tape stops at the end of its last track. It does not loop.
- The same rules should apply to every control the reader answers to, including lock screens, headphones and cars.

These are requests from the creator, not protection. The files inside are ordinary MP3s.

## 4. Telling tapes apart

A reader keeps one copy of each tape. Opening a tape it already has replaces that copy.

- When `id` is present, it alone identifies the tape. Writers should create a random UUID for each new tape, and keep it when exporting the same tape again.
- `id` must be 1 to 64 characters from `A–Z a–z 0–9 . _ -`, starting with a letter or digit.
- When `id` is absent, the identity is `created`, a hyphen, then the title in lower case with each run of whitespace replaced by one hyphen and every character outside `a–z 0–9 -` removed. *Summer Vibes*, made on 1 June 2024, becomes `2024-06-01-summer-vibes`. Two tapes with the same date and title are then treated as the same tape, which is why writers should include an `id`.

## 5. Notes

Notes are UTF-8 Markdown.

- When a tape has no `notes` field, readers must look for `notes/mixtape.md` and use it if it is there. Tapes made before this field existed keep their liner notes in that file.
- A `notes` path that points to a missing entry is not an error. The reader carries on without that note.
- Notes come from someone else. Readers must not run scripts or HTML in them, and should not load remote images.

## 6. Opening a tape

A reader must refuse a file when any of these is true. The codes are used by the sample tapes. What the listener sees is up to the reader.

| Code | Reason |
|---|---|
| `not_an_archive` | The file is not a readable ZIP archive |
| `manifest_missing` | There is no `manifest.json` at the top level |
| `manifest_invalid` | The manifest is not valid JSON, a required field is missing, or a field has the wrong type or an invalid value |
| `wrong_format` | `format` is missing or is not `"mixtape"` |
| `unsupported_version` | `version` is higher than the reader supports |
| `no_tracks` | `tracks` is empty |
| `unsafe_path` | A path breaks the rules in section 2 |
| `cover_missing` | The cover is not in the archive |
| `track_missing` | A track file is not in the archive |

When several apply, a reader may report any one of them.

A reader must not refuse a file for these:

- a field it does not know, which it ignores
- a `playback_mode` it does not know, which it treats as `cassette`
- an entry in the archive that the manifest does not mention
- a missing note

## 7. Security

Tapes arrive by message and email, so a reader must treat every one as untrusted.

- **Never build a file path from an unchecked value.** This covers `id` and `created` as well as the path fields. A reader that names a folder after the tape must check both against sections 2 and 4 first, because a value such as `../settings` would otherwise reach outside the tape's own folder.
- Check that each extracted file lands inside the tape's folder, as well as checking its path.
- Extract only the entries the manifest refers to.
- Extract to a temporary folder and move it into place at the end, so a failed import cannot damage a tape that is already there.
- Set a limit on the unpacked size of each entry. 1 MB is plenty for the manifest and for each note.
- Copy audio to disk as a stream. Tapes of 250 MB are normal.

## 8. Rights

The format has no copy protection. Whoever makes a tape is responsible for having the right to share what is on it.
