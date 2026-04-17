# SESX to Logic Pro Converter — Design Spec

**Date:** 2026-04-17  
**Revised:** 2026-04-18

## Overview

A Python CLI tool that converts Adobe Audition `.sesx` session files into `.aaf` (Advanced Authoring Format) files that Logic Pro opens natively via File → Open. Scope is limited to track/clip arrangement and audio file relocation. No automation, effects, markers, or bus routing.

AAF is an industry-standard interchange format with full Logic Pro import support — no template, no binary plist reverse-engineering, no manual steps for the user.

## Architecture

Single script: `converter.py`. Three functions, one entry point.

```
converter.py
├── parse_sesx(sesx_path) → list[dict]
├── write_aaf(tracks, out_path, session_name)
└── main()  # argparse entry point
```

## Data Flow

1. `main()` parses CLI args (`input.sesx`, `--output session.aaf`)
2. `parse_sesx()` reads the `.sesx` XML and returns a list of track dicts:
   ```python
   [{"name": str, "clips": [{"name": str, "start": float, "duration": float, "src_offset": float, "file": str}]}]
   ```
   Times are in seconds (converted from `.sesx` sample-based values using the session's `sampleRate`).
3. `write_aaf()` uses the `aaf2` Python library to produce a valid `.aaf` file:
   - One `CompositionMob` (the timeline)
   - One `MasterMob` + `SourceMob` per unique audio file (with a `NetworkLocator` pointing to the file path)
   - One sound slot per track, with `SourceClip`s and `Filler`s at the correct positions

## CLI Usage

```
python converter.py input.sesx --output session.aaf
```

The user then opens `session.aaf` in Logic Pro via **File → Open**. Logic imports the AAF and creates a project from it.

## Dependencies

- `aaf2` — `pip install aaf2`

## Error Handling

| Condition | Behavior |
|---|---|
| `.sesx` missing or malformed | Exit with message, no output written |
| Source audio file not found | Warn, insert silence filler for that clip, continue |
| No tracks found in session | Exit with message |

## Testing

Manual integration test: run converter on a real `.sesx` file, open output in Logic Pro, verify tracks and clip positions match. Automated unit tests cover the parser only (pure XML → dict, no I/O beyond file reads).

## Out of Scope

- Volume/pan automation
- Effects chains (plugins, EQ, compression)
- Bus/send routing
- Markers and region metadata
- GUI
- Direct `.logicx` output
