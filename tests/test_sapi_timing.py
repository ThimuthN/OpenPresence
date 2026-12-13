import io
import os
import subprocess
import wave
from pathlib import Path

import pytest

from openpresence.sapi_timing import parse_poses, synthesize_sapi_timed
from openpresence.voice import voice_available


def test_maps_native_visemes_and_closes_at_audio_end():
    assert parse_poses('0,21\n50,6\n100,7\n150,18',200)==[
        [0,'closed'],[50,'wide'],[100,'round'],[150,'teeth'],[200,'closed']]


@pytest.mark.parametrize('raw',['','0,21','0,6\n-1,7','2,23','2,6\n201,7','not,a,pose','0,6\n'*4097])
def test_invalid_timing_falls_back(raw):
    assert parse_poses(raw,200)==[]


def test_worker_passes_text_only_as_file(monkeypatch):
    from openpresence import sapi_timing
    monkeypatch.setattr(sapi_timing,'native_worker',lambda:Path('nonexistent-op-sapi-test.exe'))
    text='He said "$env:OP_WAV"; café.'
    def run(command, *, env, **kwargs):
        assert text not in command[-1]
        assert Path(env['OP_TEXT']).read_text(encoding='utf-8-sig')==text
        assert kwargs['timeout']==60 and kwargs['check']
        with wave.open(env['OP_WAV'],'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(16000);out.writeframes(b'\0'*6400)
        Path(env['OP_POSES']).write_text('0,21\n50,6\n100,7',encoding='utf-8')
    monkeypatch.setattr(sapi_timing.subprocess,'run',run)
    wav,poses=synthesize_sapi_timed(text,165)
    assert wav[:4]==b'RIFF' and poses[-1]==[200,'closed']


@pytest.mark.skipif(os.name!='nt' or not voice_available(),reason='Requires actual Windows SAPI')
def test_windows_system_speech_with_valid_timing_or_amplitude_fallback():
    diagnostics={}
    audio,poses=synthesize_sapi_timed('Mom, we see you. Hello from OpenPresence.',165,diagnostics=diagnostics)
    with wave.open(io.BytesIO(audio)) as wav:
        end=wav.getnframes()*1000//wav.getframerate()
        pcm=wav.readframes(wav.getnframes())
        assert len(pcm)==wav.getnframes()*wav.getnchannels()*wav.getsampwidth()
        assert any(pcm) and 0<end<=180000
    if poses:
        assert poses[-1]==[end,'closed']
        assert [t for t,_ in poses]==sorted(t for t,_ in poses)
        assert all(0<=t<=end for t,_ in poses)
    # Do not advertise amplitude fallback as native timing. The separate gate
    # below remains a hard failure on Windows when explicitly requested.
    print('Windows speech animation:', 'validated events' if poses else 'amplitude fallback')


@pytest.mark.skipif(os.name!='nt' or os.getenv('OPENPRESENCE_REQUIRE_NATIVE_TIMING')!='1',
                    reason='Strict experimental SAPI timing gate; run dedicated Windows workflow')
def test_native_windows_sapi_timing(tmp_path):
    from openpresence.sapi_timing import native_worker
    assert voice_available(), 'The strict gate requires an installed Windows speech engine.'
    worker = native_worker()
    assert worker.is_file(), 'Build the native helper before running the strict gate.'
    phrase = 'Mom, we see you. Hello from OpenPresence.'
    diagnostics = {}
    audio, poses = synthesize_sapi_timed(phrase, 165, diagnostics=diagnostics)
    with wave.open(io.BytesIO(audio)) as wav:
        end = wav.getnframes() * 1000 // wav.getframerate()
    assert diagnostics.get('backend') == 'native-byte-offset', repr(diagnostics)
    assert len(poses) > 5 and poses[-1] == [end, 'closed'], repr(diagnostics)
    assert {p for _, p in poses} >= {'closed', 'round', 'wide'}

    # Inspect the engine's raw byte positions before conversion or pose merging.
    # Both the speech and its event clock must respond to the requested rate.
    source = tmp_path / 'text.txt'
    source.write_text(phrase, encoding='utf-8-sig')
    durations, last_events = [], []
    for rate in (135, 210):
        output = tmp_path / f'{rate}.wav'
        events = tmp_path / f'{rate}.csv'
        subprocess.run([worker, source, output, events, str(rate)], check=True, timeout=60)
        with wave.open(str(output)) as wav:
            frames, hz = wav.getnframes(), wav.getframerate()
            assert wav.getsampwidth() == 2 and wav.getnchannels() == 1
            pcm = wav.readframes(frames)
            assert len(pcm) == frames * 2 and any(pcm)
        rows = [tuple(map(int, row.split(','))) for row in events.read_text().splitlines()]
        assert 5 < len(rows) <= 4096
        offsets = [offset for offset, _ in rows]
        assert offsets == sorted(offsets)
        assert all(0 <= offset <= len(pcm) and offset % 2 == 0 and 0 <= index <= 21
                   for offset, index in rows)
        durations.append(frames * 1000 // hz)
        last_events.append(offsets[-1] * 1000 // (hz * 2))
    assert durations[0] > end > durations[1]
    assert last_events[0] > last_events[1] > 0


def test_worker_uses_synchronous_event_queue_and_reports_only_metadata(monkeypatch):
    from openpresence import sapi_timing
    monkeypatch.setattr(sapi_timing,'native_worker',lambda:Path('nonexistent-op-sapi-test.exe'))
    def run(command, *, env, **kwargs):
        assert 'synth.Speak(File.ReadAllText(textPath))' in command[-1]
        assert 'SpeakAsync(' not in command[-1]
        assert 'synth.Voice.SupportedAudioFormats' in command[-1]
        assert 'synth.SetOutputToWaveFile(wavPath, native)' in command[-1]
        with wave.open(env['OP_WAV'],'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(16000);out.writeframes(b'\0'*6400)
        Path(env['OP_POSES']).write_text('0,21\n50,6\n100,7',encoding='utf-8')
        Path(env['OP_POSES']+'.culture').write_text('en-US',encoding='utf-8')
    monkeypatch.setattr(sapi_timing.subprocess,'run',run)
    diagnostics={}
    _, poses=synthesize_sapi_timed('Private test text',165,diagnostics=diagnostics)
    assert diagnostics=={'culture':'en-US','duration_ms':200,'event_count':3,'pose_count':4,
                         'first_ms':0,'last_ms':100,'ordered':True,'sample_rate':16000}
    assert poses[-1]==[200,'closed']


def test_native_offsets_use_actual_pcm_rate_and_reject_misaligned_or_outside():
    from openpresence.sapi_timing import parse_byte_poses
    assert parse_byte_poses('0,21\n2205,6',4410,22050,2)==[]  # half-frame
    assert parse_byte_poses('0,21\n2206,6\n4410,7',4410,22050,2)==[
        [0,'closed'],[50,'wide'],[100,'round'],[200,'closed']]
    assert parse_byte_poses('0,6\n8822,7',4410,22050,2)==[]
    assert parse_byte_poses('20,6\n10,7',4410,22050,2)==[]


def test_native_worker_uses_generated_audio_and_byte_offsets(tmp_path,monkeypatch):
    from openpresence import sapi_timing
    worker=tmp_path/'op-sapi.exe';worker.touch()
    def invoke(command,**kwargs):
        assert command[0]==str(worker) and len(command)==5
        assert Path(command[1]).read_text(encoding='utf-8-sig')=='Test <not XML>'
        assert kwargs['timeout']==60 and kwargs['check']
        with wave.open(command[2],'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(22050);out.writeframes(b'\0'*8820)
        Path(command[3]).write_text('0,21\n2206,6\n4410,7',encoding='utf-8')
    monkeypatch.setattr(sapi_timing.subprocess,'run',invoke)
    diagnostic={}
    wav,poses=sapi_timing.synthesize_native('Test <not XML>',165,worker,diagnostic)
    assert wav[:4]==b'RIFF' and poses[-1]==[200,'closed']
    assert diagnostic['backend']=='native-byte-offset' and diagnostic['pose_count']==4
