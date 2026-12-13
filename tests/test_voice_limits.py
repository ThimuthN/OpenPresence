import asyncio
import io
import threading
import wave
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from openpresence.audio_input import AudioInputError, AudioTooLong, container_format, decode_recording
from openpresence.speech_work import SpeechBusy, SpeechWorker
from openpresence import voice
from openpresence.neural_timing import segment_poses, finish_poses


def test_busy_worker_stays_reserved_after_request_cancellation():
    worker = SpeechWorker('test-voice')
    entered = threading.Event()
    finish = threading.Event()
    def slow():
        entered.set()
        assert finish.wait(5)
        return 'finished'
    async def run():
        task = asyncio.create_task(worker.run(slow))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            with pytest.raises(SpeechBusy):
                await worker.run(lambda: 'unwanted work')
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            with pytest.raises(SpeechBusy):
                await worker.run(lambda: 'still running')
        finally:
            finish.set()
        for _ in range(100):
            try:
                assert await worker.run(lambda: 'ready') == 'ready'
                break
            except SpeechBusy:
                await asyncio.sleep(.01)
        else:
            pytest.fail('Worker did not release after actual completion')
    try:
        asyncio.run(run())
    finally:
        finish.set()
        worker._executor.shutdown(wait=True)


def test_worker_releases_after_failure():
    worker = SpeechWorker('test-failed-voice')
    def broken():
        raise RuntimeError('failed')
    async def run():
        with pytest.raises(RuntimeError, match='failed'):
            await worker.run(broken)
        assert await worker.run(lambda: 7) == 7
    try:
        asyncio.run(run())
    finally:
        worker._executor.shutdown(wait=True)


@pytest.mark.parametrize('header,expected', [(b'RIFF1234WAVE','wav'), (b'\x1a\x45\xdf\xa3','matroska'), (b'OggS','ogg'), (b'0000ftyp','mov')])
def test_supported_recording_signatures(header, expected):
    assert container_format(header) == expected


@pytest.mark.parametrize('bad', [b'#EXTM3U\nhttps://example.org/a', b'file:///etc/passwd', b'ID3', b'RIFF1234AVI '])
def test_non_recording_formats_rejected_before_native_decode(bad):
    with pytest.raises(AudioInputError):
        decode_recording(bad)


def test_duration_rejected_before_loading_model(monkeypatch):
    import sys
    model = Mock()
    monkeypatch.setitem(sys.modules, 'faster_whisper', SimpleNamespace(WhisperModel=model))
    monkeypatch.setattr(voice, '_model', None)
    def reject(_):
        raise AudioTooLong('Too long')
    monkeypatch.setattr(voice, 'decode_recording', reject)
    with pytest.raises(AudioTooLong):
        voice.transcribe(b'audio')
    model.assert_not_called()


def test_audio_limit_http_status_and_error_privacy(monkeypatch):
    import importlib
    mod = importlib.import_module('openpresence.app')
    headers = {'x-op-token': mod.TOKEN}
    def fail(error):
        def op(*_):
            raise error
        return op
    with TestClient(mod.app) as client:
        monkeypatch.setattr(mod,'transcribe',fail(AudioTooLong('Recording too long.')))
        assert client.post('/api/transcribe',headers=headers,files={'audio':('a',b'a')}).status_code == 413
        monkeypatch.setattr(mod,'transcribe',fail(AudioInputError('Invalid recording.')))
        assert client.post('/api/transcribe',headers=headers,files={'audio':('a',b'a')}).status_code == 400
        monkeypatch.setattr(mod,'transcribe',fail(RuntimeError('secret local path')))
        result = client.post('/api/transcribe',headers=headers,files={'audio':('a',b'a')})
        assert result.status_code == 503 and 'secret local path' not in result.text
        monkeypatch.setattr(mod,'synthesize_timed',fail(SpeechBusy('Still busy.')))
        result = client.post('/api/speech',headers=headers,json={'text':'Hello','timing':True})
        assert result.status_code == 409 and result.json()['detail'] == 'Still busy.'


def test_predicted_phoneme_timing_and_chunk_offset():
    vocab = {'m':1, 'a':2, 'u':3, 'i':4, 'f':5}
    phones = 'mauif?'
    durations = [2,3,4,5,6,7,2]
    samples = sum(durations)*600
    first = segment_poses(phones,durations,vocab,samples)
    assert first == [[0,'closed'],[125,'open'],[225,'round'],[350,'wide'],[500,'teeth'],[675,'closed']]
    next_chunk = segment_poses(phones,durations,vocab,samples,samples)
    poses = finish_poses(first+next_chunk, samples*2)
    assert poses[-1] == [1450,'closed']
    assert [p[0] for p in poses] == sorted(p[0] for p in poses)
    assert segment_poses(phones,[1,2],vocab,samples) is None
    assert segment_poses(phones,durations,vocab,1) is None
    assert segment_poses(phones,[2,3,4,float('nan'),6,7,2],vocab,samples) is None


def test_neural_timing_api_uses_actual_result_metadata(monkeypatch):
    import sys
    import json
    class Result:
        pred_dur = [2,3,4,5,2]
        def __iter__(self):
            return iter(('Maui','mau',[0.05]*9600))
    class Pipeline:
        def __init__(self,**kw):
            self.model=SimpleNamespace(vocab={'m':1,'a':2,'u':3})
        def __call__(self,*args,**kw):
            yield Result()
    monkeypatch.setitem(sys.modules,'kokoro',SimpleNamespace(KPipeline=Pipeline))
    monkeypatch.setattr(voice,'_neural_pipelines',{})
    audio, poses = voice.synthesize_timed('Maui',165,'kokoro','af_heart')
    with wave.open(io.BytesIO(audio)) as wav:
        assert wav.getnframes() == 9600
    assert [225,'round'] in poses and poses[-1] == [400,'closed']
    assert len(json.dumps(poses)) < 5500


def test_real_pyav_wave_duration_and_format():
    pytest.importorskip('av')
    def wave_data(seconds):
        buf=io.BytesIO()
        with wave.open(buf,'wb') as wav:
            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(24000)
            wav.writeframes(b'\x00\x00'*(24000*seconds))
        return buf.getvalue()
    samples=decode_recording(wave_data(2))
    assert samples.dtype.name == 'float32' and len(samples)==32000
    with pytest.raises(AudioTooLong):
        decode_recording(wave_data(66))
    with pytest.raises(AudioInputError):
        decode_recording(b'RIFF1234WAVE')


@pytest.mark.parametrize('container,codec,suffix', [('webm','libopus','webm'), ('ogg','libopus','ogg'), ('mp4','aac','m4a')])
def test_real_browser_audio_container_decoding(tmp_path, container, codec, suffix):
    pytest.importorskip('av')
    import shutil
    import subprocess
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        pytest.skip('ffmpeg encoder is not installed')
    target = tmp_path / ('synthetic.'+suffix)
    subprocess.run([ffmpeg,'-nostdin','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=2',
                    '-c:a',codec,'-f',container,str(target)],check=True,timeout=20,capture_output=True)
    samples = decode_recording(target.read_bytes())
    assert 31500 <= len(samples) <= 33000
    assert samples.dtype.name == 'float32' and float(abs(samples).max()) > .001
