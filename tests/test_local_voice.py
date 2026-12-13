"""Studio is optional. The explicit integration gate requires actual staged assets."""
import hashlib
import io
import os
from pathlib import Path
import sys
import wave

import pytest

from openpresence import local_voice, voice


def test_uninstalled_studio_cannot_silently_change_speech_provider(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_STUDIO_DIR', str(tmp_path))
    monkeypatch.setattr(voice.subprocess, 'run', lambda *a, **k: pytest.fail('Unexpected fallback'))
    assert not local_voice.available()
    assert not local_voice.warmup()
    with pytest.raises(RuntimeError, match='unavailable'):
        voice.synthesize_timed('Test', 165, 'studio', 'af_heart')


def test_frozen_app_ignores_external_model_override(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_STUDIO_DIR', str(tmp_path))
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    assert local_voice._root() == Path(local_voice.__file__).resolve().parents[1] / 'studio_voice'


def test_equal_length_tampering_rejected_before_model_loading(tmp_path):
    name = 'tokenizer.json'
    (tmp_path / name).write_bytes(b' ' * local_voice.ASSETS[name][0])
    with pytest.raises(RuntimeError, match='verification'):
        local_voice._read(tmp_path, name)


def test_legacy_pack_and_independently_verified_vectors(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_STUDIO_DIR', str(tmp_path))
    monkeypatch.setattr(local_voice, '_ready', lambda root: True)
    original = ['af_heart', 'am_michael', 'bf_emma', 'bm_george']
    for name in original + ['am_echo']:
        data = name.encode()
        monkeypatch.setitem(local_voice.ASSETS, name + '.bin', (len(data), hashlib.sha256(data).hexdigest()))
        (tmp_path / (name + '.bin')).write_bytes(data)
    (tmp_path / 'am_echo.bin').write_bytes(b'X' * len('am_echo'))
    assert local_voice.available() and local_voice.available_voices() == original
    (tmp_path / 'am_echo.bin').write_bytes(b'am_echo')
    assert local_voice.available_voices() == ['af_heart', 'am_michael', 'am_echo', 'bf_emma', 'bm_george']


def test_style_interpolation_preserves_inputs_and_exact_endpoints(monkeypatch):
    np = pytest.importorskip('numpy')
    observed = []
    class Model:
        def run(self, _, inputs):
            observed.append(inputs['style'].copy())
            return [np.ones(12000, dtype='float32') * .2]
    vectors = {'af_heart':np.zeros((510,1,256),dtype='float32'),
               'am_puck':np.ones((510,1,256),dtype='float32')}
    monkeypatch.setattr(local_voice, '_ready', lambda root: True)
    monkeypatch.setattr(local_voice, '_engine', lambda root: (Model(), {'a':1}))
    monkeypatch.setattr(local_voice, '_lexicon', lambda root, accent: {'test':'a'})
    monkeypatch.setattr(local_voice, '_styles', lambda root, name: vectors[name])
    for percent in (0, 34, 100, 0):
        local_voice.synthesize('test', 165, 'af_heart', 'am_puck', percent)
    assert len(observed) == 4
    for style, value in zip(observed, (0, .34, 1, 0)):
        assert style.shape == (1,256) and style.dtype == np.float32
        assert np.allclose(style, value)
    assert not vectors['af_heart'].any() and np.all(vectors['am_puck'] == 1)


@pytest.mark.parametrize('text,rate,name', [
    ('hello', 165, '../am_michael'), ('', 165, 'af_heart'),
    ('x' * 3001, 165, 'af_heart'), ('hello', 301, 'af_heart'),
])
def test_invalid_requests_fail_before_loading(text, rate, name):
    with pytest.raises(ValueError):
        voice.synthesize(text, rate, 'studio', name)


def test_conversational_normalization_and_inflections():
    assert local_voice._words('Meow! Iʼm Ink\nThat’ll work — I‘ll help…') == [
        'Meow', '!', "I'm", 'Ink', ',', "That'll", 'work', ',', "I'll", 'help', '.', '.', '.']
    assert local_voice._pronounce("That'll", {'that':'ðæt'}) == 'ðætəl'
    assert local_voice._pronounce("would've", {'would':'wʊd'}) == 'wʊdəv'
    assert local_voice._pronounce("I'll", {"I'll":'ˌIl'}) == 'ˌIl'
    assert local_voice._words('OpenPresence: 3:05 PM, 2,500 and 12.5%.') == [
        'Open', 'Presence', ':', 'three', 'oh', 'five', 'PM', ',', 'two', 'thousand',
        'five', 'hundred', 'and', 'twelve', 'point', 'five', 'percent', '.']
    entries = {'what': 'wʌt', 'minute': 'mɪnɪt', 'question': 'kwɛsʧən', 'watch': 'wɑʧ',
               'priority': 'pɹaɪɔɹɪti', 'respond': 'ɹɪspɑnd', 'help': 'hɛlp', 'run': 'ɹʌn'}
    assert local_voice._pronounce("what's", entries) == 'wʌts'
    assert local_voice._pronounce('minutes', entries) == 'mɪnɪts'
    assert local_voice._pronounce('questions', entries) == 'kwɛsʧənz'
    assert local_voice._pronounce('watches', entries) == 'wɑʧɪz'
    assert local_voice._pronounce('priorities', entries) == 'pɹaɪɔɹɪtiz'
    assert local_voice._pronounce('responded', entries) == 'ɹɪspɑndɪd'
    assert local_voice._pronounce('helped', entries) == 'hɛlpt'
    assert local_voice._pronounce('running', entries) == 'ɹʌnɪŋ'


def test_english_voice_attempts_unfamiliar_names_but_preserves_dictionary_and_initialisms():
    entries = {'A':'eɪ', 'I':'aɪ', 'Lina':'lˈinə'}
    assert local_voice._pronounce('Priya',entries) == 'pɹˈijə'
    assert local_voice._pronounce('Miya',entries) == 'mˈijə'
    assert local_voice._pronounce("Riya's",entries) == 'ɹˈijəz'
    assert local_voice._pronounce('Shafi',entries) == 'ʃˈɑfi'
    assert local_voice._pronounce('Lina',entries) == entries['Lina']
    assert local_voice._pronounce('AI',entries) == 'eɪ aɪ'
    assert local_voice._name_phones('A'*60) == ''
    assert local_voice._name_phones('TTS') == ''


def test_bounded_segments_keep_word_order():
    chunks = list(local_voice._segments('dog cat. ' * 250, {'dog': 'dɔɡ', 'cat': 'kæt'}))
    assert all(0 < len(chunk) <= 240 for chunk in chunks)
    assert ' '.join(chunks) == ('dɔɡ kæt. ' * 250).strip()


def test_trim_preserves_interior_pauses_and_quiet_edges():
    np = pytest.importorskip('numpy')
    pcm = np.zeros(48000, dtype='float32')
    pcm[12000] = .07
    pcm[36000] = -.05
    assert np.array_equal(local_voice._trim(pcm), pcm[10800:39601])
    with pytest.raises(RuntimeError, match='silent'):
        local_voice._trim(np.zeros(24000))


@pytest.mark.skipif(os.getenv('OPENPRESENCE_REQUIRE_STUDIO_VOICE') != '1',
                    reason='Requires staged Studio files and the CPU ONNX runtime')
def test_offline_studio_voices(monkeypatch):
    import socket
    monkeypatch.setattr(socket, 'create_connection', lambda *a, **k: pytest.fail('Network access'))
    assert local_voice.available()
    assert local_voice.warmup()
    for accent in ('us','gb'):
        lexicon = local_voice._lexicon(local_voice._root(), accent)
        assert local_voice._pronounce('Meow', lexicon) in ('miˈW', 'mɪˈW')
    _, vocab = local_voice._engine(local_voice._root())
    assert set(''.join(local_voice._NAME_UNITS.values())) <= vocab.keys()
    voices = set()
    for name in local_voice.available_voices():
        audio, poses = voice.synthesize_timed('Your meeting starts in ten minutes.', 165, 'studio', name)
        assert poses == []  # This graph only produces waveform data.
        with wave.open(io.BytesIO(audio)) as f:
            assert (f.getframerate(), f.getsampwidth(), f.getnchannels()) == (24000, 2, 1)
            assert 12000 < f.getnframes() < 240000
            assert any(f.readframes(f.getnframes()))
        voices.add(audio)
    assert len(voices) == len(local_voice.VOICES) == 16
