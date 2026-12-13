import hashlib

import pytest

from openpresence import recognition


def test_included_transcription_never_downloads(monkeypatch, tmp_path):
    monkeypatch.setattr(recognition.sys, 'frozen', True, raising=False)
    monkeypatch.setenv('OPENPRESENCE_STT_MODEL', 'should-not-be-downloaded')
    monkeypatch.setattr(recognition, '__file__', str(tmp_path / 'app' / 'recognition.py'))
    monkeypatch.setattr(recognition, 'FILES', {'model.bin':hashlib.sha256(b'valid').hexdigest()})
    folder = tmp_path / 'tiny.en'
    folder.mkdir()
    calls = []

    def factory(*args, **kwargs):
        calls.append((args, kwargs))

    with pytest.raises(RuntimeError, match='missing'):
        recognition.load_recognizer(factory)
    (folder/'model.bin').write_bytes(b'bad')
    with pytest.raises(RuntimeError, match='verification'):
        recognition.load_recognizer(factory)
    assert not calls
    (folder/'model.bin').write_bytes(b'valid')
    recognition.load_recognizer(factory)
    assert calls == [((str(folder),), {'device':'cpu', 'compute_type':'int8', 'local_files_only':True})]


def test_source_keeps_selected_recognizer(monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_STT_MODEL', 'local-path')
    assert recognition.load_recognizer(lambda model, **kw: model) == 'local-path'


def test_frozen_capability_requires_model_voice_detector_and_decoder(monkeypatch, tmp_path):
    monkeypatch.setattr(recognition.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(recognition, '__file__', str(tmp_path / 'app' / 'recognition.py'))
    missing = set()
    monkeypatch.setattr(recognition.importlib.util, 'find_spec', lambda m: None if m in missing else object())
    assert not recognition.available()
    model = tmp_path / 'tiny.en'
    model.mkdir()
    for filename in recognition.FILES:
        (model / filename).write_bytes(b'present')
    assert not recognition.available()
    detector = tmp_path / 'faster_whisper' / 'assets' / 'silero_vad_v6.onnx'
    detector.parent.mkdir(parents=True)
    detector.write_bytes(b'present')
    assert recognition.available()
    for module in ('faster_whisper', 'av', 'numpy', 'ctranslate2', 'onnxruntime', 'tokenizers'):
        missing.add(module)
        assert not recognition.available()
        missing.clear()
    (model / 'tokenizer.json').unlink()
    assert not recognition.available()
