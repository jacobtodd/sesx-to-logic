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
