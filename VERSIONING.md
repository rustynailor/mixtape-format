# How the format changes

A tape made today should still play in ten years, and a new tape should play on an old player wherever that is possible.

## Changes that keep the version number

An optional field can be added at any time, as long as a reader that ignores it still plays the tape properly. Readers ignore fields they do not know, so older players carry on working.

A new playback mode can also be added. Older readers treat it as a cassette.

## Changes that need a new version number

`version` goes up only when an older reader would get the tape wrong. Examples are a new required field, a different audio format, or a change to what an existing field means.

A reader refuses a tape whose `version` is higher than it supports, and should tell the listener that the player needs updating.

## Never

- An existing field is not given a new meaning within a version.
- A name that has been removed is not used again.

## Making a change

Each change updates `SPEC.md`, the schema and the samples together, and adds a line below.

## History

**Version 1, draft**

- First published description of the format.
- `notes` and `id` on the tape are new. Tapes made before them are still valid.
