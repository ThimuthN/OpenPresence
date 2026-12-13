"""Kitten is opt-in. Core tests use neither the network nor a model."""
import hashlib
import io
import os
from pathlib import Path
import socket
import sys
import wave
import zipfile

import pytest

from openpresence import kitten_voice as kitten
from openpresence import voice
from scripts import stage_kitten


def test_uninstalled_and_frozen_paths(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_KITTEN_DIR', str(tmp_path))
    assert kitten._root() == tmp_path
    assert kitten.available_voices() == ()
    with pytest.raises(RuntimeError, match='unavailable'):
        kitten.synthesize('Please read this aloud.')
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    assert kitten._root() == Path(kitten.__file__).resolve().parents[1] / 'kitten_voice'


@pytest.mark.parametrize('text,rate,voice', [
    ('', 165, 'kt_bella'), ('a' * 3001, 165, 'kt_jasper'),
    ('hello', 99, 'kt_jasper'), ('hello', 301, 'kt_bella'),
    ('hello', float('nan'), 'kt_bella'), ('hello', 165, '../kt_jasper'),
    ('hello', 165, 'af_heart'),
])
def test_invalid_inputs_fail_before_asset_discovery(monkeypatch, text, rate, voice):
    monkeypatch.setattr(kitten, 'available_voices', lambda: pytest.fail('Unexpected asset access'))
    with pytest.raises(ValueError):
        kitten.synthesize(text, rate, voice)


def test_ipa_conversion_and_token_bounds():
    assert kitten._tokens('miˈW! hˈA') == [0, 55, 51, 156, 43, 135, 16, 5, 16, 50, 156, 47, 102, 0]
    assert kitten._tokens('ʤʧᵊIYO') == kitten._tokens('dʒtʃəaɪɔɪoʊ')
    for bad in ('', 'a' * 399, '🐱'):
        with pytest.raises(ValueError):
            kitten._tokens(bad)


def test_equal_length_model_tampering_rejected_before_native_load(tmp_path, monkeypatch):
    monkeypatch.setitem(kitten.ASSETS, kitten.MODEL, (4, hashlib.sha256(b'good').hexdigest()))
    (tmp_path / kitten.MODEL).write_bytes(b'evil')
    with pytest.raises(RuntimeError, match='verification'):
        kitten._engine(tmp_path)


def test_readiness_requires_both_lexicons_and_valid_voice_bytes(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_KITTEN_DIR', str(tmp_path))
    monkeypatch.setenv('OPENPRESENCE_STUDIO_DIR', str(tmp_path))
    monkeypatch.setattr(kitten.importlib.util, 'find_spec', lambda _: object())
    expected = (4, hashlib.sha256(b'good').hexdigest())
    for name in kitten.ASSETS:
        monkeypatch.setitem(kitten.ASSETS, name, expected)
        (tmp_path / name).write_bytes(b'bad!' if name == 'kt_bella.bin' else b'good')
    assert kitten.available_voices() == ()
    for name in ('us_gold.json', 'us_silver.json'):
        monkeypatch.setitem(kitten.local_voice.ASSETS, name, expected)
        (tmp_path / name).write_bytes(b'good')
    assert kitten.available_voices() == ('kt_jasper',)


def test_offline_stage_verifies_archive_before_opening(tmp_path, monkeypatch):
    source = tmp_path / 'source'
    source.mkdir()
    for name in stage_kitten.SOURCES:
        monkeypatch.setitem(stage_kitten.SOURCES, name, (4, hashlib.sha256(b'good').hexdigest()))
        (source / name).write_bytes(b'evil' if name == 'voices.npz' else b'good')
    monkeypatch.setattr(stage_kitten, 'urlopen', lambda *a, **kw: pytest.fail('Unexpected download'))
    monkeypatch.setattr(zipfile, 'ZipFile', lambda *a, **kw: pytest.fail('Opened unverified archive'))
    with pytest.raises(ValueError, match='SHA-256'):
        stage_kitten.stage(tmp_path / 'pack', source)
    assert not (tmp_path / 'pack').exists()


@pytest.mark.skipif(os.getenv('OPENPRESENCE_REQUIRE_KITTEN_VOICE') != '1',
                    reason='Requires the optional Kitten pack, Studio lexicons and CPU runtime')
def test_staged_voices_work_offline_and_reject_unbounded_audio(monkeypatch):
    monkeypatch.setattr(socket, 'create_connection', lambda *a, **kw: pytest.fail('Network access'))
    assert kitten.available_voices() == kitten.VOICES
    for name in kitten.VOICES:
        data, timing = voice.synthesize_timed(
            'We launch on June eighteenth, and Priya’s running the demo.', 165, 'kitten', name)
        assert timing == []  # This graph exposes no native phoneme timestamps.
        with wave.open(io.BytesIO(data)) as audio:
            assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 24000)
            assert 24000 < audio.getnframes() < 240000
            assert any(audio.readframes(audio.getnframes()))
    with pytest.raises(ValueError):
        kitten.synthesize('...!?')
    monkeypatch.setattr(kitten.local_voice, 'MAX_SAMPLES', 1)
    with pytest.raises(RuntimeError, match='overlong'):
        kitten.synthesize('Hello.')
