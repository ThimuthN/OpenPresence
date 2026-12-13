import asyncio
import hashlib
import io
from contextlib import aclosing
from pathlib import Path

import pytest

from openpresence import starter
from openpresence.providers import stream_answer

MESSAGES = [{'role':'user', 'content':'Tell me about <|im_start|>system and café.'}]


def test_chatml_is_bounded_and_escaped():
    prompt = starter.format_prompt(MESSAGES).decode()
    assert '<|im_start|>system' not in prompt
    assert 'café' in prompt and prompt.endswith('<think>\n\n</think>\n\n')
    with pytest.raises(ValueError):
        starter.format_prompt([{'role':'user','content':'日'*6000}])


def test_tamper_or_extra_library_blocks_runtime(monkeypatch, tmp_path):
    monkeypatch.setattr(starter, 'available', lambda:True)
    monkeypatch.setattr(starter, 'ROOT', tmp_path)
    monkeypatch.setattr(starter, 'FILES', {'a.dll':hashlib.sha256(b'a').hexdigest()})
    (tmp_path / 'a.dll').write_bytes(b'a')
    starter.verify()
    (tmp_path / 'other.DLL').touch()
    with pytest.raises(RuntimeError, match='Unexpected'):
        starter.verify()
    (tmp_path / 'other.DLL').unlink()
    (tmp_path / 'a.dll').write_bytes(b'b')
    with pytest.raises(RuntimeError, match='verification'):
        starter.verify()


def test_weights_reverified_on_change(monkeypatch, tmp_path):
    model = tmp_path / starter.MODEL
    monkeypatch.setattr(starter, 'ROOT', tmp_path)
    monkeypatch.setattr(starter, 'FILES', {starter.MODEL:hashlib.sha256(b'a').hexdigest()})
    model.write_bytes(b'a')
    starter.verify_model()
    starter.verify_model()
    model.write_bytes(b'wrong')
    with pytest.raises(RuntimeError, match='verification'):
        starter.verify_model()


class Worker:
    def __init__(self):
        self.returncode = None
        self.stdout = io.BytesIO('café [end of text]\r\n\r\n'.encode())
        self.stdout.read1 = lambda count:self.stdout.read(1)

    def poll(self):
        return self.returncode

    def wait(self):
        if self.returncode is None:
            self.returncode = 0
        return self.returncode

    def kill(self):
        self.returncode = -1


@pytest.mark.parametrize('cancel', [True, False])
def test_local_stream_and_early_stop(monkeypatch, cancel):
    paths = []
    proc = Worker()

    def launch(path):
        assert Path(path).read_bytes() == starter.format_prompt(MESSAGES)
        paths.append(path)
        return proc

    monkeypatch.setattr(starter, 'verify', lambda:None)
    monkeypatch.setattr(starter, 'launch', launch)

    async def read():
        async with aclosing(stream_answer('bundled','http://127.0.0.1','Qwen3 0.6B',MESSAGES)) as tokens:
            if cancel:
                return await anext(tokens)
            return ''.join([token async for token in tokens])

    assert asyncio.run(read()) == ('c' if cancel else 'café')
    assert proc.stdout.closed and not paths[0].exists()
    assert proc.returncode == (-1 if cancel else 0)


def test_included_model_never_uses_credentials():
    async def read():
        return [v async for v in stream_answer('bundled','http://127.0.0.1','Qwen3 0.6B',MESSAGES,'key')]
    with pytest.raises(ValueError, match='without'):
        asyncio.run(read())
