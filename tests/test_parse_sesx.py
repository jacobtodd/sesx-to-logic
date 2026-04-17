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
