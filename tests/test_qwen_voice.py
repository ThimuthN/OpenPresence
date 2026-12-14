import asyncio
import base64
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import threading
import wave

from fastapi.testclient import TestClient
import pytest

from openpresence import qwen_voice as engine, qwen_worker, voice
from openpresence.app import app, TOKEN
from openpresence.preferences import VoicePreferences


SETTINGS = {'voice_provider': 'qwen', 'voice': 'qd_bright', 'rate': 165,
            'voice_design': 'Quick and conversational.'}


@pytest.mark.parametrize('changes', [
    {'voice': 'kt_jasper'}, {'voice_provider': 'studio'}, {'voice': 'af_heart'},
    {'mix_voice': 'af_heart'}, {'rate': 185}, {'voice_design': 'first\nsecond'},
    {'voice_design': 'x' * 301}, {'voice_provider': 'studio', 'voice': 'af_heart'},
])
def test_engine_boundary(changes):
    with pytest.raises(ValueError):
        VoicePreferences.model_validate({**SETTINGS, **changes})


def test_settings_and_backup(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path / 'profiles.db'))
    with TestClient(app, headers={'x-op-token': TOKEN}) as client:
        value = {**SETTINGS, 'speak': True}
        assert client.put('/api/agents/default/voice', json=value).json() == value
        password = 'private local backup password'
        saved = client.post('/api/agents/default/backup', json={'password': password})
        restored = client.post('/api/agents/restore', files={'backup': ('copy.opbackup', saved.content)},
                               data={'password': password})
        assert restored.json()['voice_settings'] == value


def test_unavailable_and_integrity(tmp_path, monkeypatch):
    monkeypatch.delenv('OPENPRESENCE_QWEN_TTS_DIR', raising=False)
    assert not engine.available_voices()
    monkeypatch.setenv('OPENPRESENCE_QWEN_TTS_DIR', 'relative')
    assert not engine.available_voices()
    model = tmp_path / 'voice'
    model.write_bytes(b'good')
    monkeypatch.setattr(engine, 'ASSETS', {'voice': (4, hashlib.sha256(b'good').hexdigest())})
    monkeypatch.setattr(engine, '_paths', lambda: (Path(__file__), tmp_path))
    assert engine.available_voices() == list(engine.PRESETS)
    engine.verify_model(tmp_path)
    model.write_bytes(b'evil')
    with pytest.raises(engine.VoiceError, match='file check'):
        engine.verify_model(tmp_path)
    model.unlink()
    assert not engine.available_voices()


def test_no_secrets_in_worker_env(monkeypatch, tmp_path):
    for key in ('OPENPRESENCE_BOOTSTRAP', 'HF_TOKEN', 'OPENAI_API_KEY', 'PYTHONPATH'):
        monkeypatch.setenv(key, 'private-value')
    env = engine._worker_env(tmp_path)
    assert 'private-value' not in env.values()
    assert env['HF_HUB_OFFLINE'] == env['TRANSFORMERS_OFFLINE'] == '1'


def test_stream_and_approved_audio_share_samples(monkeypatch):
    def render(request, send, cancelled):
        assert request == {'text': 'Hello.', 'instruct': SETTINGS['voice_design']}
        for _ in range(2):
            send(b'\x12\x01' * 240)

    monkeypatch.setattr(engine, '_render', render)
    monkeypatch.setattr(engine, 'available_voices', lambda: list(engine.PRESETS))
    data = {**SETTINGS, 'text': 'Hello.', 'timing': True}
    with TestClient(app) as client:
        assert client.post('/api/speech/stream', json=data).status_code == 403
        client.headers.update({'x-op-token': TOKEN})
        assert client.post('/api/speech/stream', json={'text': 'Hello.'}).status_code == 422
        response = client.post('/api/speech/stream', json=data)
        items = [json.loads(line) for line in response.iter_lines()]
        assert items[-1] == {'done': True} and len(items) == 3
        pcm = b''.join(base64.b64decode(x['pcm']) for x in items[:-1])
        audio = client.post('/api/speech', json=data)
        assert 'x-op-visemes' not in audio.headers
        with wave.open(io.BytesIO(audio.content)) as wav:
            assert wav.getframerate() == 24000
            assert wav.readframes(480) == pcm


def test_worker_stop_preserves_next_line(monkeypatch):
    monkeypatch.setattr(qwen_worker, 'generate', lambda model, request: iter([b'aa', b'bb']))
    source = io.StringIO('{}\nstop\n{}\nnext\nnext\n')
    result = []
    qwen_worker.serve(None, source, result.append)
    assert result == [{'pcm': 'YWE='}, {'done': True}, {'pcm': 'YWE='}, {'pcm': 'YmI='}, {'done': True}]


def test_cancelled_client_releases_worker(monkeypatch):
    released = threading.Event()

    def render(request, send, cancelled):
        send(b'\x00\x01')
        if cancelled.wait(3):
            released.set()

    monkeypatch.setattr(engine, '_render', render)

    async def run():
        stream = engine.events('Hi', 'qd_warm', None)
        assert 'pcm' in await anext(stream)
        await stream.aclose()
        assert await asyncio.to_thread(released.wait, 2)

    asyncio.run(run())


def test_disconnect_discards_meeting_wav_and_releases_worker(monkeypatch):
    started, released = threading.Event(), threading.Event()

    def render(request, send, cancelled):
        send(b'\x00\x01' * 240)
        started.set()
        if cancelled.wait(3):
            released.set()

    monkeypatch.setattr(engine, '_render', render)

    async def run():
        body = json.dumps({**SETTINGS, 'text': 'Private reply.', 'timing': True}).encode()
        scope = {'type':'http', 'method':'POST', 'path':'/api/speech', 'scheme':'http',
                 'query_string':b'', 'headers':[(b'host', b'testserver'), (b'x-op-token', TOKEN.encode()),
                                                (b'content-type', b'application/json')]}
        incoming = asyncio.Queue()
        await incoming.put({'type':'http.request', 'body':body, 'more_body':False})
        output = []

        async def send(event):
            output.append(event)

        request = asyncio.create_task(app(scope, incoming.get, send))
        assert await asyncio.to_thread(started.wait, 2)
        await incoming.put({'type':'http.disconnect'})
        await asyncio.wait_for(request, 2)
        assert released.is_set()
        assert not any(event.get('body') for event in output)
        assert await engine.synthesis_worker.run(lambda: 'available') == 'available'

    asyncio.run(run())


def test_failure_has_safe_detail(monkeypatch):
    def fail(*args):
        raise RuntimeError('Do not return the prompt or path')
    monkeypatch.setattr(engine, '_render', fail)

    async def run():
        rows = [json.loads(chunk) async for chunk in engine.events('Hi', 'qd_direct', None)]
        assert len(rows) == 1 and 'error' in rows[0] and 'prompt' not in rows[0]['error']

    asyncio.run(run())


@pytest.mark.parametrize('response', [b'{"error":"cuda"}\n', b'', b'{"error":"memory"}\n', b'{}'])
def test_worker_exit_or_error(response):
    with pytest.raises(engine.VoiceError):
        engine._reply(SimpleNamespace(stdout=io.BytesIO(response)))


def test_preset_and_segmentation():
    assert engine._request('Hello', 'qd_calm', ' ')['instruct'] == engine.PRESETS['qd_calm']
    assert list(qwen_worker.phrases('Meow! <|im_end|>   Hi!')) == ['Meow! Hi!']
    assert max(map(len, qwen_worker.phrases('a ' * 1000))) <= 240
    with pytest.raises(ValueError):
        voice.synthesize('Hello', 165, 'qwen', 'af_heart')
