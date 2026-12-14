import hashlib
import threading

from fastapi.testclient import TestClient
import pytest

from openpresence import qwen_voice as voice, qwen_worker as worker, weight_check
from openpresence.app import app, TOKEN


def test_voice_cue_never_speaks_or_uses_chat(monkeypatch):
    import io
    from types import SimpleNamespace
    calls, output = [], []
    monkeypatch.setattr(worker, '_speak', lambda *args: pytest.fail('No speech on prepare'))
    worker.serve(SimpleNamespace(prepare=calls.append), io.StringIO(
        '{"prepare":true,"instruct":"Reassuring tone"}\n'), output.append)
    assert calls == ['Reassuring tone'] and output == [{'done': True}]


def test_preparation_requires_opt_in_and_uses_only_design(monkeypatch):
    calls = []
    monkeypatch.delenv('OPENPRESENCE_QWEN_PRELOAD', raising=False)
    monkeypatch.setattr(voice, 'available_voices', lambda: ['qd_calm'])
    monkeypatch.setattr(voice, 'prepare', lambda *args: calls.append(args) or True)
    data = dict(voice_provider='qwen', voice='qd_calm', voice_design='Quiet and confident.', rate=165)
    with TestClient(app) as client:
        def prepare(value):
            return client.post('/api/speech/prepare', json=value)
        assert prepare(data).status_code == 403
        client.headers.update({'x-op-token': TOKEN})
        assert prepare(data).json() == {'prepared': False}
        assert not calls
        monkeypatch.setenv('OPENPRESENCE_QWEN_PRELOAD', '1')
        assert prepare({**data, 'voice_design':'a'*301}).status_code == 422
        assert prepare({}).status_code == 422
        assert prepare(data).json() == {'prepared': True}
        assert calls == [('qd_calm', 'Quiet and confident.')]


def test_no_preparation_backlog():
    results = []
    with voice._lock:
        thread = threading.Thread(target=lambda: results.append(voice.prepare('qd_warm', None)))
        thread.start()
        thread.join(2)
        assert results == [False]


def test_only_matching_verified_file_can_skip_reading(tmp_path, monkeypatch):
    source = tmp_path / 'model.safetensors'
    source.write_bytes(b'abc')
    digest = hashlib.sha256(b'abc').hexdigest()
    marker = [2, 3, 3, 4, 5, 6]
    monkeypatch.setattr(weight_check, '_identity', lambda stream: list(marker))

    def check(expected, consumed):
        with source.open('rb') as data:
            assert weight_check.verified(data, digest, receipts=tmp_path) is expected
            assert data.tell() == consumed

    check(True, 3)
    check(True, 0)
    receipt = next(tmp_path.glob('.verified-*.json'))
    receipt.write_text('broken')
    check(True, 3)
    marker[-1] += 1
    source.write_bytes(b'bad')
    check(False, 3)
    with source.open('rb') as data:
        assert not weight_check.verified(data, digest)


def test_changed_during_check_and_unavailable_metadata(tmp_path, monkeypatch):
    from io import BytesIO
    data = b'audio'
    digest = hashlib.sha256(data).hexdigest()
    identity = iter([[1], [2], None])
    monkeypatch.setattr(weight_check, '_identity', lambda stream: next(identity))
    assert not weight_check.verified(BytesIO(data), digest, receipts=tmp_path)
    assert weight_check.verified(BytesIO(data), digest, receipts=tmp_path)
    assert not list(tmp_path.iterdir())


def test_trimming_preserves_speech_and_internal_silence():
    np = pytest.importorskip('numpy')
    quiet = np.zeros(1200)
    speech = np.full(80, .4)
    chunks = list(worker.trim_start([quiet, speech, quiet, speech]))
    assert [len(part) for part in chunks] == [680, 1200, 80]
    assert np.array_equal(chunks[0][-80:], speech)
    assert list(worker.trim_start([quiet])) == []
    with pytest.raises(ValueError):
        list(worker.trim_start([np.array([np.nan])]))
