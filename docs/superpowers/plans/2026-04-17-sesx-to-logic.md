# SESX to Logic Pro Converter — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI that converts Adobe Audition `.sesx` session files into `.aaf` files that Logic Pro opens natively via File → Open — no templates, no manual steps.

**Architecture:** Single `converter.py` with three functions: `parse_sesx()` (XML → track dicts), `write_aaf()` (track dicts → AAF via `aaf2` library), and `main()` (argparse entry point). Pattern mirrors the existing `protools-to-logic/ptx_to_aaf.py`.

**Tech Stack:** Python 3.10+, `xml.etree.ElementTree` (stdlib), `argparse` (stdlib), [`aaf2`](https://pypi.org/project/aaf2/) (`pip install aaf2`)

---

## File Map

| File | Purpose |
|---|---|
| `converter.py` | Main script — parse_sesx, write_aaf, main |
| `tests/fixtures/test.sesx` | Minimal .sesx fixture for parser tests |
| `tests/test_parse_sesx.py` | Unit tests for parse_sesx |
| `tests/test_write_aaf.py` | Integration test for write_aaf |
| `requirements.txt` | `aaf2` dependency |
| `.gitignore` | Exclude venv, .DS_Store, *.pyc, *.aaf |

---

## Task 1: Project scaffold

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`

- [ ] **Step 1: Create .gitignore**

```
# .gitignore
__pycache__/
*.pyc
.DS_Store
venv/
*.aaf
```

- [ ] **Step 2: Create requirements.txt**

```
aaf2
```

- [ ] **Step 3: Install dependency**

```bash
cd /Users/jacobtodd/Projects/sesx-to-logic
pip install aaf2
```

Expected: `Successfully installed aaf2-...`

- [ ] **Step 4: Commit**

```bash
git add .gitignore requirements.txt
git commit -m "chore: project scaffold with aaf2 dependency"
```

---

## Task 2: SESX fixture and parser

**Files:**
- Create: `tests/fixtures/test.sesx`
- Create: `tests/test_parse_sesx.py`
- Create: `converter.py` (parse_sesx only)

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

- [ ] **Step 2: Write the failing tests**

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


def test_clip_timing_seconds():
    tracks = parse_sesx(FIXTURE)
    clip = tracks[0]['clips'][0]
    assert clip['start'] == pytest.approx(0.0)
    assert clip['duration'] == pytest.approx(3.0)    # 132300 / 44100
    assert clip['src_offset'] == pytest.approx(0.0)  # sourceIn / sampleRate


def test_clip_file_path():
    tracks = parse_sesx(FIXTURE)
    assert tracks[0]['clips'][0]['file'] == '/tmp/narration.wav'


def test_second_track_clip_start():
    tracks = parse_sesx(FIXTURE)
    clip = tracks[1]['clips'][0]
    assert clip['start'] == pytest.approx(1.0)       # 44100 / 44100
    assert clip['duration'] == pytest.approx(5.0)    # 220500 / 44100
```

- [ ] **Step 3: Run tests to verify they fail**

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
import sys
import xml.etree.ElementTree as ET


def parse_sesx(sesx_path):
    try:
        tree = ET.parse(sesx_path)
    except FileNotFoundError:
        sys.exit(f"File not found: {sesx_path}")
    except ET.ParseError as e:
        sys.exit(f"Malformed XML in {sesx_path}: {e}")

    root = tree.getroot()
    session = root.find('session') if root.tag == 'sesx' else root
    if session is None:
        sys.exit(f"No <session> element found in {sesx_path}")

    sample_rate = float(session.get('sampleRate', 44100))
    tracks = []

    for audio_track in session.findall('.//audioTrack'):
        clips = []
        for clip in audio_track.findall('audioClip'):
            file_path = clip.get('absoluteSourcePath') or clip.get('file', '')
            clips.append({
                'name': clip.get('name', ''),
                'start':      float(clip.get('startTime', 0))  / sample_rate,
                'duration':   float(clip.get('duration', 0))   / sample_rate,
                'src_offset': float(clip.get('sourceIn', 0))   / sample_rate,
                'file': file_path,
            })
        tracks.append({
            'name': audio_track.get('name', f'Track {audio_track.get("index", "")}'),
            'clips': clips,
        })

    return tracks


def write_aaf(tracks, out_path, session_name='Session'):
    pass  # implemented in Task 3


def main():
    pass  # implemented in Task 4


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

## Task 3: AAF writer

**Files:**
- Modify: `converter.py` — implement `write_aaf`
- Create: `tests/test_write_aaf.py`

The `write_aaf` function follows the same pattern as `ptx_to_aaf.py` in the existing protools-to-logic project:
- One `CompositionMob` holds the full timeline
- Each unique audio file gets a `SourceMob` (physical file descriptor) + `MasterMob` (reference level)
- Each track becomes a sound slot with `SourceClip`s at sample-accurate positions and `Filler`s in gaps
- Audio files referenced via `NetworkLocator` (file URI)

- [ ] **Step 1: Write the failing integration test**

Create `tests/test_write_aaf.py`:

```python
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from converter import write_aaf
import aaf2


def make_wav(path, nframes=44100, sample_rate=44100, channels=1, bits=16):
    import struct, wave
    with wave.open(path, 'w') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(bits // 8)
        wf.setframerate(sample_rate)
        wf.writeframes(b'\x00' * nframes * channels * (bits // 8))


def test_aaf_file_is_created(tmp_path):
    wav = str(tmp_path / 'test.wav')
    make_wav(wav)
    tracks = [{'name': 'Track 1', 'clips': [
        {'name': 'c1', 'start': 0.0, 'duration': 1.0, 'src_offset': 0.0, 'file': wav}
    ]}]
    out = str(tmp_path / 'out.aaf')
    write_aaf(tracks, out)
    assert os.path.exists(out)


def test_aaf_has_composition_mob(tmp_path):
    wav = str(tmp_path / 'test.wav')
    make_wav(wav)
    tracks = [{'name': 'Vocals', 'clips': [
        {'name': 'v1', 'start': 0.0, 'duration': 1.0, 'src_offset': 0.0, 'file': wav}
    ]}]
    out = str(tmp_path / 'out.aaf')
    write_aaf(tracks, out)

    with aaf2.open(out, 'r') as f:
        comps = [m for m in f.content.mobs if isinstance(m, aaf2.mobs.CompositionMob)]
        assert len(comps) == 1


def test_missing_audio_warns_and_continues(tmp_path, capsys):
    tracks = [{'name': 'Track 1', 'clips': [
        {'name': 'ghost', 'start': 0.0, 'duration': 1.0, 'src_offset': 0.0,
         'file': '/nonexistent/ghost.wav'}
    ]}]
    out = str(tmp_path / 'out.aaf')
    write_aaf(tracks, out)
    captured = capsys.readouterr()
    assert 'warning' in captured.out.lower() or 'not found' in captured.out.lower()
    assert os.path.exists(out)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_write_aaf.py -v
```

Expected: FAIL — `write_aaf` is a no-op

- [ ] **Step 3: Implement write_aaf**

Replace the `write_aaf` stub in `converter.py`:

```python
def write_aaf(tracks, out_path, session_name='Session'):
    import aaf2
    from aaf2.rational import AAFRational
    from aaf2.auid import AUID
    import pathlib

    SAMPLE_RATE = 44100
    edit_rate = AAFRational(SAMPLE_RATE, 1)
    PCM_COMPRESSION = AUID('04020202-0000-0000-060e-2b3404010101')

    def parse_wav_info(path):
        import struct, wave
        try:
            with wave.open(path, 'r') as wf:
                return wf.getnframes(), wf.getnchannels(), wf.getframerate(), wf.getsampwidth() * 8
        except Exception:
            # Fallback for RF64/non-standard WAV
            try:
                with open(path, 'rb') as f:
                    f.read(4); f.read(4); f.read(4)  # RIFF, size, WAVE
                    while True:
                        cid = f.read(4)
                        if len(cid) < 4: return None
                        sz = struct.unpack('<I', f.read(4))[0]
                        if cid == b'fmt ':
                            fmt = f.read(min(sz, 40))
                            _, nch, sr, _, ba, bits = struct.unpack_from('<HHLLHH', fmt)
                            if sz > 16: f.read(sz - 16)
                        elif cid == b'data':
                            nframes = sz // (nch * (bits // 8)) if bits and nch else 0
                            return nframes, nch, sr, bits
                        else:
                            f.read(sz + sz % 2)
            except Exception:
                return None

    file_mob_cache = {}

    def get_or_create_mobs(f, wav_path):
        if wav_path in file_mob_cache:
            return file_mob_cache[wav_path]

        info = parse_wav_info(wav_path)
        if info is None:
            return None
        nframes, nchannels, sr, bits = info
        block_align = nchannels * (bits // 8)

        src = f.create.SourceMob()
        src.name = pathlib.Path(wav_path).name
        desc = f.create.PCMDescriptor()
        desc['SampleRate'].value        = AAFRational(sr, 1)
        desc['AudioSamplingRate'].value  = AAFRational(sr, 1)
        desc['Channels'].value           = nchannels
        desc['QuantizationBits'].value   = bits
        desc['BlockAlign'].value         = block_align
        desc['AverageBPS'].value         = sr * block_align
        desc['Length'].value             = nframes
        desc['Compression'].value        = PCM_COMPRESSION
        loc = f.create.NetworkLocator()
        loc['URLString'].value = pathlib.Path(wav_path).as_uri()
        desc['Locator'].append(loc)
        src.descriptor = desc
        slot = src.create_sound_slot(edit_rate=AAFRational(sr, 1))
        slot.slot_id = 1
        null_clip = f.create.SourceClip(media_kind='sound', length=nframes)
        slot.segment.length = nframes
        slot.segment.components.append(null_clip)
        f.content.mobs.append(src)

        mmob = f.create.MasterMob()
        mmob.name = pathlib.Path(wav_path).stem
        m_slot = mmob.create_sound_slot(edit_rate=AAFRational(sr, 1))
        m_slot.slot_id = 1
        m_clip = f.create.SourceClip(
            media_kind='sound', length=nframes,
            mob_id=src.mob_id, slot_id=1, start=0)
        m_slot.segment.length = nframes
        m_slot.segment.components.append(m_clip)
        f.content.mobs.append(mmob)

        file_mob_cache[wav_path] = (mmob, nframes)
        return mmob, nframes

    with aaf2.open(out_path, 'w') as f:
        comp = f.create.CompositionMob()
        comp.name = session_name
        f.content.mobs.append(comp)

        for slot_id, track in enumerate(tracks, start=1):
            t_slot = comp.create_sound_slot(edit_rate=edit_rate)
            t_slot.slot_id = slot_id
            t_slot.name = track['name']
            cursor = 0  # running position in samples

            for clip in track['clips']:
                start_samples = int(clip['start'] * SAMPLE_RATE)
                duration_samples = int(clip['duration'] * SAMPLE_RATE)
                src_offset_samples = int(clip['src_offset'] * SAMPLE_RATE)

                if start_samples > cursor:
                    gap = start_samples - cursor
                    t_slot.segment.components.append(
                        f.create.Filler(media_kind='sound', length=gap))
                    cursor += gap

                wav_path = clip['file']
                if not os.path.exists(wav_path):
                    print(f"Warning: audio file not found, inserting silence: {wav_path}")
                    t_slot.segment.components.append(
                        f.create.Filler(media_kind='sound', length=duration_samples))
                    cursor += duration_samples
                    continue

                result = get_or_create_mobs(f, wav_path)
                if result is None:
                    print(f"Warning: could not read audio file, inserting silence: {wav_path}")
                    t_slot.segment.components.append(
                        f.create.Filler(media_kind='sound', length=duration_samples))
                    cursor += duration_samples
                    continue

                mmob, file_nframes = result
                src_off = min(src_offset_samples, max(0, file_nframes - 1))
                length = min(duration_samples, file_nframes - src_off)
                if length <= 0:
                    length = 1

                t_slot.segment.components.append(f.create.SourceClip(
                    media_kind='sound',
                    length=length,
                    mob_id=mmob.mob_id,
                    slot_id=1,
                    start=src_off,
                ))
                cursor += length

            t_slot.segment.length = cursor
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_write_aaf.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add converter.py tests/test_write_aaf.py
git commit -m "feat: aaf writer using aaf2 library"
```

---

## Task 4: CLI wiring

**Files:**
- Modify: `converter.py` — implement `main()`

- [ ] **Step 1: Implement main()**

Replace the `main` stub in `converter.py`:

```python
def main():
    parser = argparse.ArgumentParser(
        description='Convert Adobe Audition .sesx sessions to .aaf for Logic Pro import'
    )
    parser.add_argument('input', help='Path to .sesx file')
    parser.add_argument('--output', required=True, help='Path to write .aaf file')
    args = parser.parse_args()

    tracks = parse_sesx(args.input)
    if not tracks:
        sys.exit("No audio tracks found in the session file.")

    session_name = os.path.splitext(os.path.basename(args.input))[0]
    write_aaf(tracks, args.output, session_name=session_name)
    print(f"Done: {args.output}")
    print("Open in Logic Pro via: File → Open → select the .aaf file")


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: Run all tests**

```bash
python -m pytest tests/ -v
```

Expected: all tests pass

- [ ] **Step 3: Integration test — run a real conversion**

```bash
python converter.py /path/to/real.sesx --output /tmp/test_output.aaf
```

Expected output:
```
Done: /tmp/test_output.aaf
Open in Logic Pro via: File → Open → select the .aaf file
```

- [ ] **Step 4: Verify in Logic Pro**

Open Logic Pro → **File → Open** → select `/tmp/test_output.aaf`. Logic will import it and ask where to copy the audio. Point it at the folder containing the original audio files. Verify:
- Track count matches the `.sesx` session
- Track names match
- Clips appear at the correct positions on the timeline

- [ ] **Step 5: Commit**

```bash
git add converter.py
git commit -m "feat: CLI entry point, end-to-end wiring"
```
