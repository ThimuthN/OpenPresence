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


class PipeWorker:
    def __init__(self):
        import io
        import queue
        self.stdin = io.BytesIO()
        self.stdout = self
        self.lines = queue.Queue()
        self.reading = threading.Event()
        self.killed = threading.Event()
        self.dead = False
        self.closed = False

    def readline(self, limit):
        self.reading.set()
        return self.lines.get(timeout=3)

    def poll(self):
        return -1 if self.dead else None

    def kill(self):
        self.dead = True
        self.killed.set()
        self.lines.put(b'')

    def wait(self, timeout):
        assert self.dead

    def close(self):
        self.closed = True


@pytest.fixture
def pipe(monkeypatch, tmp_path):
    from pathlib import Path
    proc = PipeWorker()
    monkeypatch.setattr(voice, 'available_voices', lambda: ['qd_warm'])
    monkeypatch.setattr(voice, '_paths', lambda: (Path(__file__), tmp_path))
    monkeypatch.setattr(voice, 'verify_model', lambda *args, **kwargs: None)
    monkeypatch.setattr(voice.subprocess, 'Popen', lambda *args, **kwargs: proc)
    yield proc
    voice.close()


def test_warmup_waits_for_post_load_readiness(pipe):
    result = []
    thread = threading.Thread(target=lambda: result.append(voice.warmup()))
    thread.start()
    try:
        assert pipe.reading.wait(1)
        assert not result and not voice.ready()
        pipe.lines.put(b'{"ready":true}\n')
        thread.join(1)
        assert result == [True] and voice.ready()
        assert not pipe.stdin.getvalue()
        assert voice.warmup() and voice.ready()
        pipe.kill()
        assert not voice.ready()
    finally:
        voice.close()
        thread.join(2)
    assert pipe.closed and pipe.stdin.closed and not voice.ready()


@pytest.mark.parametrize('message', [b'', b'{"error":"cuda"}\n', b'{"done":true}\n', b'{"ready":1}\n'])
def test_failed_warmup_does_not_leave_dead_process(pipe, message):
    pipe.lines.put(message)
    assert voice.warmup() is False
    assert pipe.dead and pipe.closed and pipe.stdin.closed
    assert not voice.ready() and voice._idle is None


def test_stop_during_background_warmup_cancels_waiter_not_loader(pipe):
    waiting = threading.Thread(target=voice.warmup)
    waiting.start()
    try:
        assert pipe.reading.wait(1)
        cancel = threading.Event()
        job = threading.Thread(target=lambda: voice.synthesize('Hello.', 'qd_warm', cancelled=cancel))
        job.start()
        cancel.set()
        job.join(1)
        assert not job.is_alive() and not pipe.dead and not pipe.stdin.getvalue()
    finally:
        voice.close()
        waiting.join(2)
    assert not waiting.is_alive() and pipe.dead and not voice.ready()


def test_hung_worker_is_reaped_before_private_input(pipe, monkeypatch):
    monkeypatch.setattr(voice, 'LOAD_TIMEOUT', .05)
    with pytest.raises(voice.VoiceError, match='startup timed out'):
        voice.synthesize('Do not leak this', 'qd_calm')
    assert pipe.dead and pipe.closed and pipe.stdin.closed
    assert not voice.ready() and not voice._idle


@pytest.mark.parametrize('expires', ['stall', 'total'])
def test_watchdog_tracks_load_and_packet_progress_but_stays_bounded(pipe, monkeypatch, expires):
    clock = 0
    monkeypatch.setattr(voice, 'monotonic', lambda: clock)
    cancel = threading.Event()
    with voice._watch(pipe, cancel, loading=True):
        clock = 190
        assert not pipe.killed.wait(.25)
    with pytest.raises(voice.VoiceError, match='synthesis timed out'):
        with voice._watch(pipe, cancel) as progress:
            for _ in range(3):
                clock += 80
                progress()
            assert not pipe.killed.wait(.25)
            if expires == 'total':
                clock += 80
                progress()
                clock += 41
            else:
                clock += 91
            assert pipe.killed.wait(1)


def test_worker_handshake_follows_graph_warmup_and_sync(monkeypatch):
    import io
    import sys
    from types import SimpleNamespace

    output = io.StringIO()
    phases = []
    model = SimpleNamespace(warmup=lambda: phases.append('graphs'))
    def synchronized():
        assert not output.getvalue()
        phases.append('sync')
    cuda = SimpleNamespace(is_available=lambda: True, is_bf16_supported=lambda: True,
                           synchronize=synchronized)
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(
        cuda=cuda, bfloat16=None, set_num_threads=lambda n: None))
    monkeypatch.setitem(sys.modules, 'faster_qwen3_tts', SimpleNamespace(
        FasterQwen3TTS=SimpleNamespace(from_pretrained=lambda *args, **kwargs: model)))
    monkeypatch.setattr(worker, 'os', SimpleNamespace(name='posix', getenv=lambda key: None))
    monkeypatch.setattr(worker, 'sys', SimpleNamespace(
        stdin=io.StringIO(), stdout=output, stderr=io.StringIO(), argv=['worker', 'local']))
    worker.main()
    assert phases == ['graphs', 'sync']
    assert output.getvalue().strip() == '{"ready": true}'


def test_kitten_preparation_is_local_authenticated_and_nonblocking(monkeypatch):
    from openpresence import kitten_voice as kitten

    calls = []
    monkeypatch.setattr(kitten, 'available_voices', lambda: ('kt_bella',))
    monkeypatch.setattr(kitten, '_engine', lambda root: calls.append('load'))
    monkeypatch.setattr(kitten.local_voice, '_lexicon', lambda *args: None)
    monkeypatch.setattr(kitten, 'synthesize', lambda *args: pytest.fail('No audio on prepare'))
    path = '/api/speech/prepare'
    data = dict(voice_provider='kitten', voice='kt_bella')
    with TestClient(app) as client:
        assert client.post(path, json=data).status_code == 403
        client.headers.update({'x-op-token': TOKEN})
        with kitten._lock:
            assert client.post(path, json=data).json() == {'prepared': False}
        assert client.post(path, json={**data, 'voice': 'kt_jasper'}).json() == {'prepared': False}
        assert not calls
        assert client.post(path, json=data).json() == {'prepared': True}
        assert calls == ['load']


def test_kitten_prepare_failure_releases_engine(monkeypatch):
    from openpresence import kitten_voice as kitten

    monkeypatch.setattr(kitten, 'available_voices', lambda: ('kt_bella',))
    monkeypatch.setattr(kitten.local_voice, '_lexicon', lambda *args: None)

    def fail(root):
        raise RuntimeError('bad asset')

    monkeypatch.setattr(kitten, '_engine', fail)
    assert not kitten.prepare('kt_bella')
    assert not kitten._lock.locked()
