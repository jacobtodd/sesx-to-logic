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
                nch = sr = bits = None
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
                            nframes = sz // (nch * (bits // 8)) if (bits and nch and sr) else 0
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

            for clip in sorted(track['clips'], key=lambda c: c['start']):
                start_samples = int(clip['start'] * SAMPLE_RATE)
                duration_samples = int(clip['duration'] * SAMPLE_RATE)
                src_offset_samples = int(clip['src_offset'] * SAMPLE_RATE)

                if start_samples < cursor:
                    print(f"Warning: clip '{clip['name']}' overlaps previous clip, shifting to {cursor / SAMPLE_RATE:.3f}s")
                    start_samples = cursor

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

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if not os.path.isdir(out_dir):
        sys.exit(f"Output directory does not exist: {out_dir}")

    session_name = os.path.splitext(os.path.basename(args.input))[0]
    write_aaf(tracks, args.output, session_name=session_name)
    print(f"Done: {args.output}")
    print("Open in Logic Pro via: File → Open → select the .aaf file")


if __name__ == '__main__':
    main()
