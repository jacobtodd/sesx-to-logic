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
