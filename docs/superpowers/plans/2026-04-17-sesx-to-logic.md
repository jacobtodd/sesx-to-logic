# SESX to Logic Pro Converter — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI that converts Adobe Audition `.sesx` session files into Logic Pro `.logicx` project bundles, moving audio files into the bundle.

**Architecture:** Single `converter.py` script with three functions — `parse_sesx()`, `build_logicx()`, and `main()`. A hand-crafted template `.logicx` bundle is cloned for every conversion; its binary plist is patched with new tracks/clips using prototype-cloning (read the template's existing track/clip entries as prototypes, clone and modify for each new track).

**Tech Stack:** Python 3.10+, `xml.etree.ElementTree` (stdlib), `plistlib` (stdlib), `argparse` (stdlib), `shutil` (stdlib)

---

## File Map

| File | Purpose |
|---|---|
| `converter.py` | Main script — parse_sesx, build_logicx, main |
| `inspect_template.py` | One-time utility to print template plist structure |
| `tests/fixtures/test.sesx` | Minimal .sesx fixture for parser tests |
| `template/` | Directory to hold the hand-crafted template.logicx |
| `.gitignore` | Exclude venv, .DS_Store, *.pyc |

---

## Task 1: Project scaffold

**Files:**
- Create: `.gitignore`
- Create: `template/.gitkeep`

- [ ] **Step 1: Create .gitignore**

```
# .gitignore
__pycache__/
*.pyc
.DS_Store
venv/
*.logicx
!template/template.logicx
```

- [ ] **Step 2: Create template placeholder**

```bash
touch /Users/jacobtodd/Projects/sesx-to-logic/template/.gitkeep
```

- [ ] **Step 3: Commit**

```bash
cd /Users/jacobtodd/Projects/sesx-to-logic
git add .gitignore template/.gitkeep
git commit -m "chore: project scaffold"
```

---

## Task 2: SESX fixture and parser

**Files:**
- Create: `tests/fixtures/test.sesx`
- Create: `converter.py` (parse_sesx function only)

- [ ] **Step 1: Create test fixture**

Create `tests/fixtures/test.sesx`:

```xml
<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<sesx version="1.0">
    <session appBuild="20.0.0.41" appVersion="20.0" audioChannelType="stereo" bitDepth="32" duration="264600" sampleRate="44100">
        <tracks>
            <audioTrack index="0" name="Narration" visible="true">
                <audioClip absoluteSourcePath="/tmp/narration.wav" file="narration.wav" name="narration" startTime="0" duration="132300" sourceIn="0" sourceOut="132300"/>
            </audioTrack>
            <audioTrack index="1" name="Music" visible="true">
                <audioClip absoluteSourcePath="/tmp/music.wav" file="music.wav" name="music" startTime="44100" duration="220500" sourceIn="0" sourceOut="220500"/>
            </audioTrack>
        </tracks>
    </session>
</sesx>
```

- [ ] **Step 2: Write the failing test**

Create `tests/test_parse_sesx.py`:

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from converter import parse_sesx
import pytest

FIXTURE = os.path.join(os.path.dirname(__file__), 'fixtures', 'test.sesx')

def test_parse_returns_two_tracks():
    tracks = parse_sesx(FIXTURE)
    assert len(tracks) == 2

def test_track_names():
    tracks = parse_sesx(FIXTURE)
    assert tracks[0]['name'] == 'Narration'
    assert tracks[1]['name'] == 'Music'

def test_clip_timing():
    tracks = parse_sesx(FIXTURE)
    clip = tracks[0]['clips'][0]
    assert clip['start'] == pytest.approx(0.0)
    assert clip['duration'] == pytest.approx(3.0)   # 132300 / 44100

def test_clip_file_path():
    tracks = parse_sesx(FIXTURE)
    assert tracks[0]['clips'][0]['file'] == '/tmp/narration.wav'

def test_second_track_clip_start():
    tracks = parse_sesx(FIXTURE)
    clip = tracks[1]['clips'][0]
    assert clip['start'] == pytest.approx(1.0)      # 44100 / 44100
    assert clip['duration'] == pytest.approx(5.0)   # 220500 / 44100
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd /Users/jacobtodd/Projects/sesx-to-logic
python -m pytest tests/test_parse_sesx.py -v
```

Expected: `ModuleNotFoundError: No module named 'converter'`

- [ ] **Step 4: Implement parse_sesx**

Create `converter.py`:

```python
import argparse
import os
import shutil
import sys
import xml.etree.ElementTree as ET


def parse_sesx(sesx_path):
    try:
        tree = ET.parse(sesx_path)
    except (FileNotFoundError, ET.ParseError) as e:
        sys.exit(f"Error reading {sesx_path}: {e}")

    root = tree.getroot()
    session = root.find('session') if root.tag == 'sesx' else root
    if session is None:
        sys.exit(f"Error: no <session> element found in {sesx_path}")

    sample_rate = float(session.get('sampleRate', 44100))
    tracks = []

    for audio_track in session.findall('.//audioTrack'):
        clips = []
        for clip in audio_track.findall('audioClip'):
            file_path = clip.get('absoluteSourcePath') or clip.get('file', '')
            clips.append({
                'name': clip.get('name', ''),
                'start': float(clip.get('startTime', 0)) / sample_rate,
                'duration': float(clip.get('duration', 0)) / sample_rate,
                'file': file_path,
            })
        tracks.append({
            'name': audio_track.get('name', f'Track {audio_track.get("index", "")}'),
            'clips': clips,
        })

    return tracks


def build_logicx(tracks, template_path, output_path):
    pass  # implemented in Task 5


def main():
    pass  # implemented in Task 6


if __name__ == '__main__':
    main()
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
python -m pytest tests/test_parse_sesx.py -v
```

Expected: 5 passed

- [ ] **Step 6: Commit**

```bash
git add converter.py tests/
git commit -m "feat: sesx parser with tests"
```

---

## Task 3: Template creation + plist inspector

**Files:**
- Create: `inspect_template.py`

**Prerequisites:** You must create `template/template.logicx` by hand before Task 4.

- [ ] **Step 1: Create the template in Logic Pro**

1. Open Logic Pro → File → New → Empty Project
2. Add one Audio track (click the `+` button, choose Audio)
3. Record or drag any short audio file onto the track to create one region
4. File → Save As → save as `template.logicx` inside `/Users/jacobtodd/Projects/sesx-to-logic/template/`
5. Quit Logic Pro

- [ ] **Step 2: Write the inspector**

Create `inspect_template.py`:

```python
#!/usr/bin/env python3
import plistlib
import os
import sys
import json


def summarize(obj, depth=0, max_depth=5, max_list=2):
    if depth > max_depth:
        return '…'
    if isinstance(obj, dict):
        return {k: summarize(v, depth + 1, max_depth, max_list) for k, v in list(obj.items())[:30]}
    if isinstance(obj, list):
        if not obj:
            return []
        sample = [summarize(obj[0], depth + 1, max_depth, max_list)]
        if len(obj) > 1:
            sample.append(f'… ({len(obj)} items total)')
        return sample
    if isinstance(obj, bytes):
        return f'<bytes len={len(obj)}>'
    return obj


def main():
    template_path = sys.argv[1] if len(sys.argv) > 1 else 'template/template.logicx'
    project_data = os.path.join(template_path, 'projectData')
    if not os.path.exists(project_data):
        sys.exit(f"Not found: {project_data}\nRun: python inspect_template.py path/to/template.logicx")

    with open(project_data, 'rb') as f:
        data = plistlib.load(f)

    print(json.dumps(summarize(data), indent=2, default=str))


if __name__ == '__main__':
    main()
```

- [ ] **Step 3: Run the inspector and capture output**

```bash
cd /Users/jacobtodd/Projects/sesx-to-logic
python inspect_template.py template/template.logicx 2>&1 | tee template_structure.txt
```

Read the output. You are looking for:
- A list (array) of dicts that represent audio tracks — look for entries containing a track name string matching the name you gave your track in Logic
- Within a track entry, a list of region/clip dicts — look for entries containing timing numbers and a reference to an audio filename

Common key names seen in Logic Pro project plists: `"tracks"`, `"edlTrackList"`, `"audioTrackList"`, `"pluginTracks"`. The clip/region list is often nested inside the track dict. Note down:
1. The key path to the track list (e.g., `plist["tracks"]`)
2. The key name for a track's name field (e.g., `"name"`)
3. The key name for a track's clip/region list (e.g., `"clips"` or `"regions"`)
4. The key names for clip start, duration, and audio file reference

You will use these in Task 5.

- [ ] **Step 4: Commit**

```bash
git add inspect_template.py template/
git commit -m "feat: template inspector utility"
```

---

## Task 4: Audio file copying

**Files:**
- Modify: `converter.py` — fill in the audio-copy portion of `build_logicx`

This part of `build_logicx` is independent of the plist structure and can be implemented immediately.

- [ ] **Step 1: Write failing test for audio copy**

Add to `tests/test_build_logicx.py` (create file):

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from converter import build_logicx
import plistlib


def make_fake_template(tmp_path):
    template = tmp_path / 'fake_template.logicx'
    template.mkdir()
    (template / 'Media').mkdir()
    plist = {'tracks': [{'name': 'Audio 1', 'clips': [{'name': 'r', 'start': 0.0, 'duration': 1.0, 'file': 'r.wav'}]}]}
    with open(template / 'projectData', 'wb') as f:
        plistlib.dump(plist, f, fmt=plistlib.FMT_BINARY)
    return str(template)


def test_audio_files_copied_into_media(tmp_path):
    src_audio = tmp_path / 'hello.wav'
    src_audio.write_bytes(b'RIFF')

    tracks = [{'name': 'Track 1', 'clips': [
        {'name': 'hello', 'start': 0.0, 'duration': 1.0, 'file': str(src_audio)}
    ]}]

    output = str(tmp_path / 'out.logicx')
    build_logicx(tracks, make_fake_template(tmp_path), output)

    assert os.path.exists(os.path.join(output, 'Media', 'hello.wav'))


def test_missing_audio_file_warns_and_continues(tmp_path, capsys):
    tracks = [{'name': 'Track 1', 'clips': [
        {'name': 'ghost', 'start': 0.0, 'duration': 1.0, 'file': '/nonexistent/ghost.wav'}
    ]}]

    output = str(tmp_path / 'out.logicx')
    build_logicx(tracks, make_fake_template(tmp_path), output)

    captured = capsys.readouterr()
    assert 'Warning' in captured.out or 'warning' in captured.out.lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_build_logicx.py -v
```

Expected: FAIL — `build_logicx` is a no-op

- [ ] **Step 3: Implement the clone + audio-copy portion of build_logicx**

Replace `build_logicx` in `converter.py`:

```python
def build_logicx(tracks, template_path, output_path):
    if not os.path.exists(template_path):
        sys.exit(
            f"Template not found: {template_path}\n"
            "Create template/template.logicx in Logic Pro first (see README)."
        )

    if os.path.exists(output_path):
        shutil.rmtree(output_path)
    shutil.copytree(template_path, output_path)

    media_dir = os.path.join(output_path, 'Media')
    os.makedirs(media_dir, exist_ok=True)

    for track in tracks:
        for clip in track['clips']:
            src = clip['file']
            if not os.path.exists(src):
                print(f"Warning: audio file not found, skipping: {src}")
                clip['_dest'] = None
                continue
            dest_name = os.path.basename(src)
            shutil.copy2(src, os.path.join(media_dir, dest_name))
            clip['_dest'] = dest_name

    _patch_plist(tracks, output_path)
```

Also add this stub so the file is valid:

```python
def _patch_plist(tracks, output_path):
    pass  # implemented in Task 5
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_build_logicx.py -v
```

Expected: 2 passed (plist patch is a no-op, tests only check file copy)

- [ ] **Step 5: Commit**

```bash
git add converter.py tests/test_build_logicx.py
git commit -m "feat: build_logicx clones template and copies audio files"
```

---

## Task 5: Plist patching

**Prerequisites:** Complete Task 3 Step 3 — you must know the plist key names from your template before writing this task.

**Files:**
- Modify: `converter.py` — implement `_patch_plist`

The strategy is prototype-cloning: read the template's existing track and clip entries, use them as structural templates, clone and modify for each new track/clip. This avoids hardcoding Logic's internal key names as long as you identify the right list in the plist.

- [ ] **Step 1: Add constants block at top of converter.py based on inspector output**

At the top of `converter.py` (after imports), add a block that documents the discovered key names. Fill these in from your Task 3 inspector output:

```python
# ── Logic plist key names (discovered via inspect_template.py) ──────────────
# Set these after running: python inspect_template.py template/template.logicx
# Look for the list of track dicts and the clip/region list within each track.

PLIST_TRACK_LIST_KEYPATH = []   # e.g. [] if tracks = plist["tracks"]
                                 # or ["document"] if tracks = plist["document"]["tracks"]
PLIST_TRACK_LIST_KEY = "tracks" # the key whose value is the list of track dicts
PLIST_TRACK_NAME_KEY = "name"   # key for track name within a track dict
PLIST_CLIP_LIST_KEY = "clips"   # key for the clip/region list within a track dict
PLIST_CLIP_NAME_KEY = "name"    # key for clip name within a clip dict
PLIST_CLIP_START_KEY = "start"  # key for clip start position (seconds or samples — check inspector)
PLIST_CLIP_DURATION_KEY = "duration"  # key for clip duration
PLIST_CLIP_FILE_KEY = "file"    # key for audio filename within a clip dict
PLIST_TIME_UNIT = "seconds"     # "seconds" or "samples" — check inspector output
PLIST_SAMPLE_RATE = 44100       # only used if PLIST_TIME_UNIT == "samples"
```

- [ ] **Step 2: Implement _patch_plist**

Replace the `_patch_plist` stub in `converter.py`:

```python
def _patch_plist(tracks, output_path):
    import plistlib
    import copy

    project_data_path = os.path.join(output_path, 'projectData')
    with open(project_data_path, 'rb') as f:
        plist = plistlib.load(f)

    # Navigate to the container dict that holds the track list
    container = plist
    for key in PLIST_TRACK_LIST_KEYPATH:
        container = container[key]

    template_tracks = container[PLIST_TRACK_LIST_KEY]
    if not template_tracks:
        sys.exit("Template has no tracks — open template.logicx in Logic and add at least one audio track with one region.")

    track_proto = template_tracks[0]
    clip_proto = track_proto[PLIST_CLIP_LIST_KEY][0] if track_proto.get(PLIST_CLIP_LIST_KEY) else {}

    def to_plist_time(seconds):
        if PLIST_TIME_UNIT == "samples":
            return int(seconds * PLIST_SAMPLE_RATE)
        return seconds

    new_tracks = []
    for track in tracks:
        new_track = copy.deepcopy(track_proto)
        new_track[PLIST_TRACK_NAME_KEY] = track['name']
        new_clips = []
        for clip in track['clips']:
            if clip.get('_dest') is None:
                continue
            new_clip = copy.deepcopy(clip_proto)
            new_clip[PLIST_CLIP_NAME_KEY] = clip['name']
            new_clip[PLIST_CLIP_START_KEY] = to_plist_time(clip['start'])
            new_clip[PLIST_CLIP_DURATION_KEY] = to_plist_time(clip['duration'])
            new_clip[PLIST_CLIP_FILE_KEY] = clip['_dest']
            new_clips.append(new_clip)
        new_track[PLIST_CLIP_LIST_KEY] = new_clips
        new_tracks.append(new_track)

    container[PLIST_TRACK_LIST_KEY] = new_tracks

    with open(project_data_path, 'wb') as f:
        plistlib.dump(plist, f, fmt=plistlib.FMT_BINARY)
```

- [ ] **Step 3: Commit**

```bash
git add converter.py
git commit -m "feat: plist patching via prototype-clone"
```

---

## Task 6: CLI wiring + integration test

**Files:**
- Modify: `converter.py` — implement `main()`

- [ ] **Step 1: Implement main()**

Replace the `main` stub in `converter.py`:

```python
def main():
    parser = argparse.ArgumentParser(
        description='Convert Adobe Audition .sesx sessions to Logic Pro .logicx bundles'
    )
    parser.add_argument('input', help='Path to .sesx file')
    parser.add_argument('--output', required=True, help='Path to write .logicx bundle')
    parser.add_argument(
        '--template',
        default=os.path.join(os.path.dirname(__file__), 'template', 'template.logicx'),
        help='Path to template .logicx bundle (default: template/template.logicx)'
    )
    args = parser.parse_args()

    tracks = parse_sesx(args.input)
    if not tracks:
        sys.exit("No audio tracks found in the session file.")

    build_logicx(tracks, args.template, args.output)
    print(f"Done: {args.output}")


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: Run all tests**

```bash
python -m pytest tests/ -v
```

Expected: all tests pass

- [ ] **Step 3: Integration test — run a real conversion**

Copy a real `.sesx` file into the project root (or use an absolute path) and run:

```bash
python converter.py /path/to/real.sesx --output /tmp/test_output.logicx
```

Expected output:
```
Done: /tmp/test_output.logicx
```

- [ ] **Step 4: Verify in Logic Pro**

Open `/tmp/test_output.logicx` in Logic Pro. Verify:
- Track count matches the `.sesx` session
- Track names match
- Clips appear at the correct positions on the timeline
- Audio plays back correctly

If Logic shows an error or the project opens blank, re-run `inspect_template.py` and check that the constants in Task 5 Step 1 are correct.

- [ ] **Step 5: Commit**

```bash
git add converter.py
git commit -m "feat: CLI entry point, end-to-end wiring"
```
