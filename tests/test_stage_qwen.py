from pathlib import Path
import hashlib
import io

import pytest

from scripts import stage_qwen as setup


def test_resume_and_verify_without_network(tmp_path, monkeypatch):
    data = b'OpenPresence'
    monkeypatch.setattr(setup, 'BLOCK', 4)
    monkeypatch.setattr(setup, 'ASSETS', {'model': (len(data), hashlib.sha256(data).hexdigest())})
    (tmp_path / 'model.part').write_bytes(data[:4])
    calls = []

    def fetch(req, timeout):
        value = req.get_header('Range')
        calls.append(value)
        first, last = map(int, value[6:].split('-'))
        stream = io.BytesIO(data[first:last+1])
        stream.status = 206
        stream.headers = {'Content-Range': f'bytes {first}-{last}/{len(data)}'}
        return stream

    monkeypatch.setattr(setup, 'urlopen', fetch)
    setup.stage(tmp_path)
    setup.stage(tmp_path, verify_only=True)
    assert calls == ['bytes=4-7', 'bytes=8-11']
    assert (tmp_path / 'model').read_bytes() == data
    assert not (tmp_path / 'model.part').exists()
    (tmp_path / 'model').write_bytes(b'wrong')
    with pytest.raises(ValueError):
        setup.stage(tmp_path)
    assert (tmp_path / 'model').read_bytes() == b'wrong'


def test_mismatch_never_published(tmp_path, monkeypatch):
    target = tmp_path / 'model'
    partial = target.with_suffix('.part')
    partial.write_bytes(b'unverified')
    with pytest.raises(ValueError):
        setup.download('model', target, 10, '0' * 64)
    assert not target.exists()
    assert partial.read_bytes() == b'unverified'


def test_no_implicit_download(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, 'urlopen', lambda *args, **kwargs: pytest.fail('Unexpected network'))
    with pytest.raises(ValueError):
        setup.stage(tmp_path, verify_only=True)
