# SESX to Logic Pro Converter — Design Spec

**Date:** 2026-04-17

## Overview

A Python CLI tool that converts Adobe Audition `.sesx` session files into Logic Pro `.logicx` project bundles. Scope is limited to track/clip arrangement and audio file relocation. No automation, effects, markers, or bus routing.

## Architecture

Single script: `converter.py`. Three functions, one entry point.

```
converter.py
├── parse_sesx(sesx_path) → list[dict]
├── build_logicx(tracks, template_path, output_path)
└── main()  # argparse entry point
```

A hand-crafted `.logicx` template (committed as `template/template.logicx`) serves as the structural anchor — a minimal Logic project with one audio track and one region, created once in Logic Pro and never regenerated programmatically.

## Data Flow

1. `main()` parses CLI args (`input.sesx`, `--output output.logicx`, `--template template/template.logicx`)
2. `parse_sesx()` reads the `.sesx` XML and returns a list of track dicts:
   ```python
   [{"name": str, "clips": [{"name": str, "start": float, "duration": float, "file": str}]}]
   ```
3. `build_logicx()` clones the template bundle, patches the binary plist via `plistlib` to inject tracks/clips, copies source audio files into `Media/` inside the bundle

## CLI Usage

```
python converter.py input.sesx --output output.logicx [--template template/template.logicx]
```

## Error Handling

| Condition | Behavior |
|---|---|
| `.sesx` missing or malformed | Exit with message, no partial output written |
| Source audio file not found | Warn and skip that clip, continue |
| Template bundle not found | Exit immediately with setup instructions |

## Template Setup

The `template/template.logicx` fixture must be created once by hand:
1. Open Logic Pro, create a new project with one audio track and one short region
2. Save as `template.logicx` and commit it to `template/`

This is the only manual step. The converter clones and patches it for every conversion.

## Testing

Manual integration tests using real `.sesx` fixture files. Success criterion: output opens in Logic Pro without errors and tracks/clips match the source session. No automated unit tests for the plist patching layer due to tight coupling with the binary format.

## Out of Scope

- Volume/pan automation
- Effects chains (plugins, EQ, compression)
- Bus/send routing
- Markers and regions metadata
- GUI
