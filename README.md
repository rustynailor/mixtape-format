# The `.mixtape` format

A mixtape in one file: the songs, a cover, the running order and the notes that go with it. You make one, send it to a friend, and they play it. There is no server and no account.

Underneath it is a ZIP archive with a JSON manifest, so you can open one with ordinary tools.

**Status:** draft of version 1.

## What is here

| | |
|---|---|
| [`SPEC.md`](SPEC.md) | The format, and the rules for software that reads or writes it |
| [`schema/manifest.schema.json`](schema/manifest.schema.json) | JSON Schema for the manifest |
| [`samples/`](samples) | Tapes that must open and files that must be refused, listed in [`index.json`](samples/index.json) |
| [`tools/mixtape_check.py`](tools/mixtape_check.py) | Checks a tape, and doubles as a small example reader |
| [`VERSIONING.md`](VERSIONING.md) | How the format can change |

## Check a tape

Needs Python 3 and nothing else.

```bash
python3 tools/mixtape_check.py old-april.mixtape
```

## Test your own player

Open every file in `samples/index.json` with your player:

- A sample with `expect` must open, and the values given must match.
- A sample with `refuse` must not open. Any refusal passes. The code says which rule the file breaks.

`schema` says whether the manifest passes the JSON Schema. A tape can fail the schema and still have to open, because readers accept some things writers must not produce.

The samples are rebuilt with `python3 tools/build_samples.py`, which needs ffmpeg.

## Licence

The specification, schema and samples are released under [CC0 1.0](LICENSES/CC0-1.0.txt), so you can use them for anything. The code in `tools/` is under the [MIT licence](LICENSES/MIT.txt).

The sample audio is generated tones and the covers are plain colours.
