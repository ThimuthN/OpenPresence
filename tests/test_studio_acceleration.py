"""No GPU dependency in CI. Exercise provider isolation and error recovery."""
import os
from types import SimpleNamespace

import pytest

from openpresence import local_voice as studio


def test_modified_accelerator_never_reaches_runtime(tmp_path, monkeypatch):
    (tmp_path / studio.DML_FILE).write_bytes(b'wrong')
    monkeypatch.setattr(studio, 'DML_ASSET', (5, '0'*64))
    with pytest.raises(RuntimeError, match='verification'):
        studio._read(tmp_path, studio.DML_FILE)


def test_failed_acceleration_retries_same_input_on_cpu_once():
    calls = []

    def fail(outputs, inputs):
        calls.append('gpu')
        raise RuntimeError('driver unavailable')

    def cpu():
        calls.append('load')
        return SimpleNamespace(run=lambda outputs, inputs: [inputs])

    session = studio._StudioSession(SimpleNamespace(run=fail), cpu)
    for text in ['first','second']:
        assert session.run(['waveform'], text) == [text]
    assert calls == ['gpu','load']
    assert not session.accelerated


def test_cpu_failure_propagates():
    def fail(*args):
        raise RuntimeError('no device')

    session = studio._StudioSession(None, lambda: SimpleNamespace(run=fail))
    with pytest.raises(RuntimeError, match='no device'):
        session.run(['waveform'], {})


@pytest.mark.skipif(os.getenv('OPENPRESENCE_REQUIRE_DIRECTML') != '1',
                    reason='Requires the optional GPU runtime and converted graph')
def test_gpu_remains_active_across_voices_and_lengths():
    assert studio.warmup()
    session, _ = studio._engine(studio._root())
    assert session.accelerated
    for voice in studio.VOICES:
        for text in ['Ready.', 'You prefer written project updates on Friday.']:
            data = studio.synthesize(text, voice=voice)
            assert data.startswith(b'RIFF') and len(data) > 8000
            assert session.accelerated
