import asyncio
from contextlib import aclosing
from io import BytesIO
import struct
from types import SimpleNamespace

import pytest

from openpresence import resident, starter


def frame(data):
    return struct.pack('<I', len(data)) + data


def fake_process(data):
    proc = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data), stopped=False)
    proc.poll = lambda: 0 if proc.stopped else None
    proc.wait = lambda: 0
    proc.kill = lambda: setattr(proc, 'stopped', True)
    return proc


def test_resident_reuses_process_and_frames_utf8(monkeypatch, tmp_path):
    proc = fake_process(b''.join(map(frame, [b'ready', b'caf\xc3', b'\xa9', b'', b'OK', b''])))
    starts = []
    monkeypatch.setenv('SystemRoot', str(tmp_path))
    monkeypatch.setenv('OPENPRESENCE_BOOTSTRAP', 'private')

    def start(args, **kwargs):
        starts.append(args)
        assert 'OPENPRESENCE_BOOTSTRAP' not in kwargs['env']
        return proc

    monkeypatch.setattr(resident.subprocess, 'Popen', start)

    async def exercise():
        worker = resident.Resident()
        for q, answer in [(b'one', 'café'), (b'two', 'OK')]:
            await worker.prepare(tmp_path, lambda: None, 'cpu')
            assert worker.state == 'ready'
            assert ''.join([s async for s in worker.stream(q, None)]) == answer
        assert len(starts) == 1
        assert proc.stdin.getvalue() == frame(b'one') + frame(b'two')
        worker.close()
        assert proc.stopped

    asyncio.run(exercise())


@pytest.mark.parametrize('tail', [frame(b'leftover') + frame(b''), frame(b'')])
def test_cancel_waits_for_clean_boundary_before_next_prompt(monkeypatch, tmp_path, tail):
    proc = fake_process(frame(b'ready-v3') + frame(b'first') + tail +
                        frame(b'reset') + frame(b'fresh') + frame(b''))
    monkeypatch.setattr(resident.subprocess, 'Popen', lambda *args, **kwargs: proc)
    monkeypatch.setenv('SystemRoot', str(tmp_path))

    async def exercise():
        worker = resident.Resident()
        await worker.prepare(tmp_path, lambda: None, 'gpu')
        async with aclosing(worker.stream(b'test', None)) as reply:
            assert await anext(reply) == 'first'
        assert not proc.stopped and worker.state == 'ready'
        assert [s async for s in worker.stream(b'next', None)] == ['fresh']
        assert proc.stdin.getvalue() == frame(b'test') + frame(b'') + frame(b'next')
        worker.close()
    asyncio.run(exercise())


def test_cancel_during_blocked_read(monkeypatch, tmp_path):
    import threading
    started, released = threading.Event(), threading.Event()

    class Output(BytesIO):
        def read(self, size):
            if self.tell() == len(frame(b'ready-v3')):
                started.set()
                assert released.wait(3)
            return super().read(size)

    class Input(BytesIO):
        def flush(self):
            if self.getvalue() == frame(b'test') + frame(b''):
                released.set()

    proc = fake_process(b'')
    proc.stdin = Input()
    proc.stdout = Output(frame(b'ready-v3') + frame(b'pending') + frame(b'') +
                         frame(b'reset') + frame(b'ok') + frame(b''))
    monkeypatch.setattr(resident.subprocess, 'Popen', lambda *args, **kwargs: proc)
    monkeypatch.setenv('SystemRoot', str(tmp_path))

    async def exercise():
        worker = resident.Resident()
        await worker.prepare(tmp_path, lambda: None, 'gpu')
        task = asyncio.create_task(anext(worker.stream(b'test', None)))
        assert await asyncio.to_thread(started.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not proc.stopped
        assert [s async for s in worker.stream(b'next', None)] == ['ok']
        worker.close()

    asyncio.run(exercise())


@pytest.mark.parametrize('bad', [b'', frame(b'unexpected'), struct.pack('<I', 4097)])
def test_missing_reset_discards_worker(bad):
    async def exercise():
        worker = resident.Resident()
        worker.interruptible = True
        proc = worker.process = fake_process(frame(b'first') + frame(b'') + bad)
        async with aclosing(worker.stream(b'test', None)) as reply:
            assert await anext(reply) == 'first'
        assert worker.process is None and proc.stopped
    asyncio.run(exercise())


def test_cancel_discards_pending_tokens():
    async def exercise():
        worker = resident.Resident()
        proc = worker.process = fake_process(frame(b'first') + frame(b'private'))
        async with aclosing(worker.stream(b'test', None)) as reply:
            assert await anext(reply) == 'first'
        assert proc.stopped and worker.state == 'off'
        assert worker.process is None
    asyncio.run(exercise())


@pytest.mark.parametrize('data', [b'', b'1', frame(b'test')[:-1], struct.pack('<I', 4097)])
def test_reject_invalid_worker_messages(data):
    with pytest.raises(RuntimeError):
        resident.read_packet(BytesIO(data))


def test_large_requests_use_existing_runner():
    async def fallback():
        yield 'long'

    async def exercise():
        worker = resident.Resident()
        worker.process = fake_process(b'')
        assert [s async for s in worker.stream(b'x' * 3585, fallback)] == ['long']
        assert worker.process.stdin.getvalue() == b''
        worker.close()
    asyncio.run(exercise())


def test_extended_worker_checks_tokens_before_fallback(monkeypatch, tmp_path):
    proc = fake_process(b''.join(map(frame, [
        b'ready-v2', b'fit', b'yes', b'', b'overflow', b'again', b''])))
    monkeypatch.setattr(resident.subprocess, 'Popen', lambda *args, **kwargs: proc)
    monkeypatch.setenv('SystemRoot', str(tmp_path))

    async def fallback():
        yield 'long'

    async def exercise():
        worker = resident.Resident()
        await worker.prepare(tmp_path, lambda: None, 'gpu')
        for prompt, expected in [(b'word '*900,'yes'),(b'0 '*5000,'long'),
                                 (b'x'*16385,'long'),(b'ok','again')]:
            assert [s async for s in worker.stream(prompt, fallback)] == [expected]
        assert not proc.stopped
        assert proc.stdin.getvalue() == frame(b'word '*900)+frame(b'0 '*5000)+frame(b'ok')
        worker.close()
    asyncio.run(exercise())


def test_resident_requires_opt_in_and_installed_helper(monkeypatch, tmp_path):
    monkeypatch.setattr(starter, 'ROOT', tmp_path / 'starter')
    monkeypatch.setattr(starter, 'available', lambda: True)
    monkeypatch.setenv('OPENPRESENCE_KEEP_MODEL', 'gpu')
    assert not starter.resident_enabled()
    path = tmp_path / 'native/bin/op-text.exe'
    path.parent.mkdir(parents=True)
    path.touch()
    assert starter.resident_enabled()
    monkeypatch.delenv('OPENPRESENCE_KEEP_MODEL')
    assert not starter.resident_enabled()


def test_recognition_preflight_uses_only_generated_silence(monkeypatch):
    from openpresence import voice
    calls = []

    def probe(samples, **options):
        assert samples == b'quiet'
        calls.append(options)
        return iter(()), None

    def decode(data):
        assert data[:4] == b'RIFF' and data[-32000:] == bytes(32000)
        return b'quiet'

    monkeypatch.setattr(voice, 'decode_recording', decode)
    monkeypatch.setattr(voice, '_recognizer', lambda: SimpleNamespace(transcribe=probe))
    monkeypatch.setattr(voice.sys, 'frozen', False, raising=False)
    voice.warm_recognition()
    assert not calls
    monkeypatch.setattr(voice.sys, 'frozen', True)
    voice.warm_recognition()
    assert [item['vad_filter'] for item in calls] == [True, False]
    assert all(item['max_new_tokens'] == 1 for item in calls)


def test_invalid_handshake_stops_worker(monkeypatch, tmp_path):
    proc = fake_process(frame(b'unready'))
    monkeypatch.setattr(resident.subprocess, 'Popen', lambda *args, **kwargs: proc)
    monkeypatch.setenv('SystemRoot', str(tmp_path))
    worker = resident.Resident()
    with pytest.raises(RuntimeError):
        asyncio.run(worker.prepare(tmp_path, lambda: None, 'gpu'))
    assert worker.state == 'off' and proc.stopped
