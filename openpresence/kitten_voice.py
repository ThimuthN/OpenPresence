"""Optional English KittenTTS Nano 0.8. Uses Studio's local US lexicons.

Adapted symbol order and input format from KittenML/KittenTTS 0.8,
Apache-2.0, kittentts/onnx_model.py. No upstream loader or downloads.
"""
from functools import lru_cache
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import re
import sys
import threading
import wave

from . import local_voice


MODEL = 'kitten_tts_nano_v0_8.onnx'
ASSETS = {
    MODEL: (24369971, 'f7b0afcbee92870b32b8e0276d855b954dc25470c9f051b376ac7eee537c76fc'),
    'kt_jasper.bin': (409600, '5e0b649453ac74ca91dfc6730fb318567fc34a24bca9e910cdb39f07e611a83f'),
    'kt_bella.bin': (409600, '0f56274d033abbb4103140ff346e4f343c31dd0d2d3a45269a0988245291330e'),
}
VOICES = ('kt_jasper', 'kt_bella')
# Both use the publisher's 0.8 prior. Bella needs a higher relative
# reading rate to keep its long pauses from dominating short replies.
_PACE = {'kt_jasper': 0.8, 'kt_bella': 0.8 * 1.34}
_lock = threading.Lock()
_SYMBOLS = (
    '$;:,.!?¡¿—…"«»"" ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ɑɐɒæɓʙβɔɕçɗɖðʤəɘɚɛɜɝɞɟʄɡɠɢʛɦɧħɥʜɨɪʝɭɬɫɮʟɱɯɰŋɳɲɴøɵɸθœɶʘɹɺɾɻʀʁɽʂʃʈʧʉʊʋⱱʌɣɤʍχʎʏʑʐʒʔʡʕʢǀǁǂǃˈˌːˑʼʴʰʱʲʷˠˤ˞↓↑→↗↘'
    "'̩'ᵻ"
)
_IDS = {char: index for index, char in enumerate(_SYMBOLS)}
_IPA = str.maketrans({
    'A': 'eɪ', 'I': 'aɪ', 'O': 'oʊ', 'W': 'aʊ', 'Y': 'ɔɪ',
    'ʤ': 'dʒ', 'ʧ': 'tʃ', 'ᵊ': 'ə',
})


def _root():
    if not getattr(sys, 'frozen', False) and os.getenv('OPENPRESENCE_KITTEN_DIR'):
        return Path(os.environ['OPENPRESENCE_KITTEN_DIR']).resolve()
    return Path(__file__).resolve().parents[1] / 'kitten_voice'


def _read(root, name):
    size, digest = ASSETS[name]
    path = root / name
    if path.is_symlink() or not path.is_file():
        raise RuntimeError('Kitten voice asset unavailable.')
    with path.open('rb') as source:
        data = source.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Kitten voice verification failed. Reinstall the voice pack.')
    return data


def available_voices():
    """Only enumerate local assets. Native dependencies load on first use."""
    root, studio = _root(), local_voice._root()
    try:
        if any(importlib.util.find_spec(m) is None for m in ('numpy', 'onnxruntime')):
            return ()
        if (root / MODEL).is_symlink() or (root / MODEL).stat().st_size != ASSETS[MODEL][0]:
            return ()
        for name in ('us_silver.json', 'us_gold.json'):
            if (studio / name).is_symlink() or (studio / name).stat().st_size != local_voice.ASSETS[name][0]:
                return ()
    except (OSError, ImportError, ValueError):
        return ()
    voices = []
    for voice in VOICES:
        try:
            _read(root, voice + '.bin')
        except (OSError, RuntimeError):
            continue
        voices.append(voice)
    return tuple(voices)


@lru_cache(maxsize=1)
def _engine(root):
    data = _read(root, MODEL)
    import onnxruntime as ort
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.cpu_count() or 1)
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    return ort.InferenceSession(data, sess_options=options, providers=['CPUExecutionProvider'])


def _tokens(phones):
    ipa = phones.translate(_IPA)
    # Separate stress marks and punctuation as in the trained tokenizer.
    sequence = ' '.join(re.findall(r'\w+|[^\w\s]', ipa))
    if not 1 <= len(sequence) <= 398 or any(c not in _IDS for c in sequence):
        raise ValueError('Unsupported Kitten speech segment.')
    return [0, *(_IDS[c] for c in sequence), 0]


def prepare(voice):
    """Load the selected local engine without synthesizing or opening devices."""
    if voice not in VOICES or not _lock.acquire(blocking=False):
        return False
    try:
        if voice not in available_voices():
            return False
        local_voice._lexicon(local_voice._root(), 'us')
        _engine(_root())
        return True
    except Exception:
        # A real request retries and reports engine or asset errors.
        return False
    finally:
        _lock.release()


def synthesize(text, rate=165, voice='kt_jasper'):
    if voice not in VOICES or not isinstance(rate, (int, float)) or not 100 <= rate <= 300:
        raise ValueError('Choose a supported Kitten voice and rate.')
    if not isinstance(text, str) or not 1 <= len(text) <= 3000:
        raise ValueError('Kitten speech requires 1 to 3,000 characters.')
    if voice not in available_voices():
        raise RuntimeError('The offline Kitten voice pack is unavailable.')
    with _lock:
        root = _root()
        entries = local_voice._lexicon(local_voice._root(), 'us')
        segments = list(local_voice._segments(text, entries, limit=112))
        if not segments:
            raise ValueError('Kitten speech needs English words or numbers.')
        if len(segments) > 64:
            raise ValueError('Shorten the text before speaking.')
        raw = _read(root, voice + '.bin')
        model = _engine(root)
        import numpy as np
        styles = np.frombuffer(raw, dtype='<f4').reshape(400, 256)
        speed = np.array([_PACE[voice] * rate / 165], dtype=np.float32)
        samples = 0
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as out:
            out.setparams((1, 2, local_voice.SAMPLE_RATE, 0, 'NONE', 'not compressed'))
            for phones in segments:
                length = min(len(text) if len(segments) == 1 else len(phones), len(styles) - 1)
                pcm = model.run(None, {
                    'input_ids': np.array([_tokens(phones)], dtype=np.int64),
                    'style': styles[length:length+1],
                    'speed': speed,
                })[0].reshape(-1)
                samples += pcm.size
                if not pcm.size or samples > local_voice.MAX_SAMPLES or not np.isfinite(pcm).all():
                    raise RuntimeError('Invalid or overlong Kitten speech.')
                # Preserve quiet final consonants instead of dropping a fixed tail.
                pcm = local_voice._trim(pcm)
                out.writeframesraw((np.clip(pcm, -1, 1) * 32767).astype('<i2').tobytes())
        return buf.getvalue()
