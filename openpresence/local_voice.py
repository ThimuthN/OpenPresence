"""Offline English Kokoro synthesis using verified ONNX and raw voice vectors.

The staged package contains data only. No remote resolution or model-specific
Python code is needed to synthesize a reply.
"""
from functools import lru_cache
import hashlib
import importlib.util
import io
import json
import logging
import os
from pathlib import Path
import re
import sys
import threading
import unicodedata
import wave


DML_FILE = 'studio-directml.onnx'
DML_ASSET = (92361047, '88ace63406462078b92d2d97355898b27c0631c2215e960a4d9921141d4e03c2')
_log = logging.getLogger(__name__)
SAMPLE_RATE = 24000
MAX_SAMPLES = 180 * SAMPLE_RATE
_lock = threading.Lock()

# Also used by the explicit build-time staging command. Verify bytes before
# handing any data to the native runtime, including in source checkouts.
ASSETS = {
    'model_quantized.onnx': (92361116, 'fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478'),
    'tokenizer.json': (3497, '77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34'),
    'af_heart.bin': (522240, 'd583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b'),
    'af_bella.bin': (522240, 'f69d836209b78eb8c66e75e3cda491e26ea838a3674257e9d4e5703cbaf55c8b'),
    'af_nicole.bin': (522240, 'cd2191ab31b914ed7b318416b0e4440fdf392ddad9106a060819aa600a64f59a'),
    'af_sarah.bin': (522240, '4409fbc125afabacc615d94db5398d847006a737b0247d6892b7a9a0007a2f0a'),
    'am_michael.bin': (522240, '1d1f21dd8da39c30705cd4c75d039d265e9bc4a2a93ed09bc9e1b1225eb95ba1'),
    'am_fenrir.bin': (522240, 'c27989f741f7ee34d273a39d8a595cc0837d35f5ced9a29b7cc162614616df43'),
    'am_puck.bin': (522240, 'fcf73c989033e9233e0b98713eca600c8c74dcc1614b37009d5450ff4a2274a0'),
    'am_echo.bin': (522240, '3968b92c3c4cd1c4416dbded36c13eaa388a90d5788d02a13e4d781f5f8cf3c3'),
    'bf_emma.bin': (522240, '669fe0647f9dd04fcab92f1439a40eeb4c8b4ab1f82e4996fe3d918ce4a63b73'),
    'bf_alice.bin': (522240, '08afa6ba24da61ea5e8efa139e5aadc938d83f0a6da5a900adaf763ac1da5573'),
    'bf_isabella.bin': (522240, '3754352c4aaa46d17f27654ab7518d65b62ad6163a0f55a5f4330c2da2c4e94f'),
    'bf_lily.bin': (522240, '5e0ee32ebe64a467124976b14e69590746f1c4ce41a12b587a50c862edfea335'),
    'bm_george.bin': (522240, 'c4b235a4c1f2cd3b939fed08b899ce9385638b763f7b73a59616c4fc9bd6c9bc'),
    'bm_daniel.bin': (522240, '6b3194bbceffb746733cbc22c8f593dd44e401a71d53895a2dca891bc595a1e8'),
    'bm_fable.bin': (522240, 'f889083196807b4adb15e9204252165f503b8d33d3982e681c52443c49d798f1'),
    'bm_lewis.bin': (522240, 'b8f671cef828c30e66fdf0b0756a76bba58f6bb3398cbbf27058642acbcedb97'),
    'us_gold.json': (3000469, 'dc414872a49a28ae6c141463d502fd945f3b2fde040484fdc47d00cc4612686f'),
    'us_silver.json': (3099517, 'de8f67be911bb6c659187b4a65fd966b6a30e56350e0f790d763210b053ac475'),
    'gb_gold.json': (2838552, '29e62f4b60261c88f7f3c2c7811ca3825978948090b72d2b27d565b729282f71'),
    'gb_silver.json': (3663898, '48131e2d92ccc41655f4543e87e0f938e71463eb5a54be7f0693bb712ebb6bce'),
}
VOICES = tuple(name[:-4] for name in ASSETS if name.endswith('.bin'))


def _root():
    if not getattr(sys, 'frozen', False) and os.getenv('OPENPRESENCE_STUDIO_DIR'):
        return Path(os.environ['OPENPRESENCE_STUDIO_DIR']).resolve()
    return Path(__file__).resolve().parents[1] / 'studio_voice'


def _ready(root):
    try:
        return (all(importlib.util.find_spec(m) is not None for m in ('numpy', 'onnxruntime'))
                and all(not (root / name).is_symlink() and (root / name).stat().st_size == size
                        for name, (size, _) in ASSETS.items() if not name.endswith('.bin')))
    except (OSError, ValueError, ImportError):
        return False


def available_voices():
    """Check each small vector separately so legacy and partial packs still work."""
    root = _root()
    voices = []
    if _ready(root):
        for voice in VOICES:
            try:
                _read(root, voice + '.bin')
            except (OSError, RuntimeError):
                continue
            voices.append(voice)
    return voices


def available():
    return bool(available_voices())


def _read(root, name):
    size, digest = DML_ASSET if name == DML_FILE else ASSETS[name]
    path = root / name
    if path.is_symlink() or not path.is_file():
        raise RuntimeError('Studio voice asset unavailable.')
    with path.open('rb') as f:
        data = f.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Studio voice files failed verification. Reinstall the voice package.')
    return data


class _StudioSession:
    # Both prepare and synthesis are serialized by _lock. DirectML requires this.
    def __init__(self, accelerated, load_cpu):
        self.accelerated = accelerated is not None
        self._load_cpu = load_cpu
        self._model = accelerated if self.accelerated else load_cpu()

    def run(self, outputs, inputs):
        if self.accelerated:
            try:
                result = self._model.run(outputs, inputs)
                import numpy as np
                if result[0].size and np.isfinite(result[0]).all():
                    return result
            except Exception:
                # Native providers expose multiple driver-specific error types.
                pass
            _log.warning('Studio GPU synthesis failed. Retrying on CPU.')
            self.accelerated = False
            self._model = None
        if self._model is None:
            self._model = self._load_cpu()
        return self._model.run(outputs, inputs)


@lru_cache(maxsize=1)
def _engine(root):
    import onnxruntime as ort
    ort.disable_telemetry_events()
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 6 if (os.cpu_count() or 1) >= 12 else min(4, os.cpu_count() or 1)
    settings.inter_op_num_threads = 1
    settings.add_session_config_entry('session.intra_op.allow_spinning', '0')
    def cpu():
        return ort.InferenceSession(_read(root, 'model_quantized.onnx'), sess_options=settings,
                                    providers=['CPUExecutionProvider'])

    accelerated = None
    if ((root / DML_FILE).is_file() and os.getenv('OPENPRESENCE_STUDIO_GPU') != '0'
            and 'DmlExecutionProvider' in ort.get_available_providers()):
        try:
            options = ort.SessionOptions()
            options.enable_mem_pattern = False
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            options.intra_op_num_threads = settings.intra_op_num_threads
            options.inter_op_num_threads = 1
            options.add_session_config_entry('session.intra_op.allow_spinning', '0')
            candidate = ort.InferenceSession(_read(root, DML_FILE), sess_options=options,
                                             providers=['DmlExecutionProvider','CPUExecutionProvider'])
            if 'DmlExecutionProvider' in candidate.get_providers():
                accelerated = candidate
        except Exception:
            _log.warning('Studio GPU initialization failed. Using CPU.')
    return _StudioSession(accelerated, cpu), json.loads(_read(root, 'tokenizer.json'))['model']['vocab']


@lru_cache(maxsize=2)
def _lexicon(root, accent):
    entries = json.loads(_read(root, accent + '_silver.json'))
    entries.update(json.loads(_read(root, accent + '_gold.json')))
    return entries


@lru_cache(maxsize=len(VOICES))
def _styles(root, voice):
    import numpy as np
    return np.frombuffer(_read(root, voice + '.bin'), dtype='<f4').reshape(-1, 1, 256)


_SMALL = ('zero one two three four five six seven eight nine ten eleven twelve '
          'thirteen fourteen fifteen sixteen seventeen eighteen nineteen').split()
_TENS = 'zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()


def _number(digits):
    if len(digits) > 9 or digits.startswith('0'):
        return ' '.join(_SMALL[int(d)] for d in digits)
    n = int(digits)
    if n < 20:
        return _SMALL[n]
    for factor, word in ((1000000, 'million'), (1000, 'thousand'), (100, 'hundred'), (10, '')):
        if n >= factor:
            part, rest = divmod(n, factor)
            head = _number(str(part)) + ' ' + word if word else _TENS[part]
            return head + (' ' + _number(str(rest)) if rest else '')


def _money(match):
    symbol, whole, fraction = match.groups()
    major = {'$':'dollar', '£':'pound', '€':'euro'}[symbol]
    value = int(whole.replace(',', ''))
    cents = int((fraction or '').ljust(2, '0'))
    words = []
    if value or not cents:
        words.append(f"{value} {major}{'' if value == 1 else 's'}")
    if cents:
        minor = ('penny' if cents == 1 else 'pence') if symbol == '£' else (
            'cent' if cents == 1 else 'cents')
        words.append(f'{cents} {minor}')
    return ' ' + ' and '.join(words) + ' '


def _words(text):
    text = unicodedata.normalize('NFKD', text.translate(str.maketrans("’‘ʼ–—", "''',,")))
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r'(?<=\w)[ \t]*[\r\n]+(?=[ \t]*\w)', ', ', text)
    text = re.sub(r'([$\u00a3\u20ac])([0-9]{1,3}(?:,[0-9]{3}){1,2}|[0-9]{1,9})(?:\.([0-9]{1,2}))?'
                  r'(?!\w|[.,][0-9])', _money, text)
    text = re.sub(r'(?i)\bopenpresence\b', 'Open Presence', text)
    text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
    text = re.sub(r'(?<=[0-9]),(?=[0-9]{3}\b)', '', text)
    text = re.sub(r'(?<=[0-9])\.(?=[0-9])', ' point ', text)
    text = re.sub(r'(?<=[0-9]):00\b', " o'clock", text)
    text = re.sub(r'(?<=[0-9]):0(?=[1-9]\b)', ' oh ', text)
    text = re.sub(r'(?<=[0-9]):(?=[0-9])', ' ', text)
    text = text.replace('%', ' percent ').replace('&', ' and ').replace('+', ' plus ')
    text = re.sub(r'[0-9]+', lambda m: ' ' + _number(m[0]) + ' ', text)
    return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)*|[.,;:!?]", text)


def _lookup(word, entries):
    value = entries.get(word) or entries.get(word.lower()) or entries.get(word.capitalize())
    return value.get('DEFAULT') if isinstance(value, dict) else value


def _plural(base):
    if base[-1] in 'szʃʒʧʤ':
        return base + 'ɪz'
    return base + ('s' if base[-1] in 'ptkfθ' else 'z')


# A limited phonetic fallback for unfamiliar capitalized names. Prefer the
# accent's dictionary. Keep acronyms, codes and ambiguous punctuation spelled.
_NAME_UNITS = {
    'ch': 'ʧ', 'sh': 'ʃ', 'ph': 'f', 'th': 'θ', 'kh': 'k', 'gh': 'ɡ',
    'ng': 'ŋ', 'qu': 'kw', 'ck': 'k', 'zh': 'ʒ', 'dh': 'd',
    'ee': 'i', 'oo': 'u', 'ie': 'i', 'ai': 'aɪ', 'ay': 'eɪ', 'au': 'ɔ',
    'ou': 'u', 'oa': 'oʊ', 'ei': 'eɪ',
    'a': 'ɑ', 'e': 'ɛ', 'i': 'i', 'o': 'oʊ', 'u': 'u',
    'b': 'b', 'c': 'k', 'd': 'd', 'f': 'f', 'g': 'ɡ', 'h': 'h', 'j': 'ʤ',
    'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'p': 'p', 'q': 'k', 'r': 'ɹ',
    's': 's', 't': 't', 'v': 'v', 'w': 'w', 'x': 'ks', 'y': 'j', 'z': 'z',
}


def _name_phones(word):
    if not re.fullmatch(r"[A-Z][a-z]{2,27}", word):
        return ''
    rest = word.lower()
    if not re.search('[aeiou]', rest) or re.search('[^aeiouy]{5}', rest):
        return ''
    stressed = False
    result = ''
    while rest:
        unit = rest[:2] if rest[:2] in _NAME_UNITS else rest[0]
        phones = _NAME_UNITS[unit]
        if rest == 'a' and stressed:
            phones = 'ə'
        elif rest == 'y':
            phones = 'i'
        elif rest.startswith('c') and rest[1:2] in ('e','i','y'):
            phones = 's'
        elif unit[0] in 'aeiou' and not stressed:
            phones = 'ˈ' + phones
            stressed = True
        result += phones
        rest = rest[len(unit):]
        if len(unit) == 1 and unit not in 'aeiou' and rest.startswith(unit):
            rest = rest[1:]
    return result


def _pronounce(word, entries):
    lower = word.lower()
    if lower == 'the':
        return 'ðə'
    if lower in ('a', 'to'):
        return 'ə' if lower == 'a' else 'tə'
    value = _lookup(word, entries)
    if value:
        return value
    # Some common contractions (that'll, would've) have no dictionary entry.
    stem, _, suffix = lower.rpartition("'")
    if stem and (base := _lookup(stem, entries)):
        if suffix in ('ll', 've', 'd'):
            return base + {'ll':'əl', 've':'əv', 'd':'d'}[suffix]
        if suffix == 're' and (are := _lookup('are', entries)):
            return base + ' ' + are
    # Most regular inflections are deliberately absent from the lexicons.
    if lower.endswith('s'):
        stem = word[:-2] if lower.endswith("'s") else word[:-1]
        base = _lookup(stem, entries)
        if not base and lower.endswith('ies'):
            base = _lookup(word[:-3] + 'y', entries)
        if not base and lower.endswith('es'):
            base = _lookup(word[:-2], entries)
        if base:
            return _plural(base)
    if lower.endswith(('ed', 'ing')):
        ending = 'ed' if lower.endswith('ed') else 'ing'
        stem = word[:-len(ending)]
        base = _lookup(stem, entries) or _lookup(stem + 'e', entries)
        if not base and len(stem) > 2 and stem[-1] == stem[-2]:
            base = _lookup(stem[:-1], entries)
        if not base and lower.endswith('ied'):
            base = _lookup(word[:-3] + 'y', entries)
        if base:
            if ending == 'ing':
                return base + 'ɪŋ'
            return base + ('ɪd' if base[-1] in 'td' else 't' if base[-1] in 'pkfsʃʧθ' else 'd')
    guessed = _name_phones(word.removesuffix("'s"))
    if guessed:
        return _plural(guessed) if word.endswith("'s") else guessed
    return ' '.join(entries[c] for c in word.upper() if c.isalpha())


def _segments(text, entries, limit=240):
    # Bound each CPU inference and keep phrase boundaries where possible.
    current = ''
    for word in _words(text):
        if word in '.,;:!?':
            if current and current[-1] not in '.,;:!?':
                current += word
            continue
        for phone in _pronounce(word, entries).split():
            if current and (len(current) + len(phone) >= limit or
                            (len(current) >= 100 and current[-1] in '.!?;')):
                yield current
                current = ''
            current = (current + ' ' + phone).strip()
    if current:
        yield current


def _trim(pcm):
    # Keep the attack, release and every interior pause. Kokoro produces
    # quiet padding on both ends, especially noticeable in streamed phrases.
    import numpy as np
    audible = np.flatnonzero(np.abs(pcm) > .001)
    if not audible.size:
        raise RuntimeError('Studio returned silent audio.')
    start = max(0, int(audible[0]) - SAMPLE_RATE // 20)
    end = int(audible[-1]) + 1 + SAMPLE_RATE * 15 // 100
    return pcm[start:end]


def warmup():
    """Load the selected local runtime before a first utterance. No audio I/O."""
    if not available():
        return False
    with _lock:
        root = _root()
        model, _ = _engine(root)
        _lexicon(root, 'us')
    # Compile device kernels with public text, without audio output or mic access.
    if model.accelerated and (root / 'af_heart.bin').is_file():
        synthesize('Ready.', voice='af_heart')
    return True


def validate_mix(voice, mix_voice, mix_percent):
    if type(mix_percent) is not int or not 0 <= mix_percent <= 100:
        raise ValueError('Choose a blend between 0 and 100 percent.')
    if mix_voice is None:
        if mix_percent:
            raise ValueError('Choose a second voice to blend.')
    elif mix_voice not in VOICES or voice not in VOICES or voice[0] != mix_voice[0]:
        raise ValueError('Choose two Studio voices with the same accent.')


def synthesize(text, rate=165, voice='af_heart', mix_voice=None, mix_percent=0):
    if voice not in VOICES or not 100 <= rate <= 300:
        raise ValueError('Choose a supported Studio voice and rate.')
    validate_mix(voice, mix_voice, mix_percent)
    if not isinstance(text, str) or not 1 <= len(text) <= 3000:
        raise ValueError('Studio speech requires 1 to 3,000 characters.')
    root = _root()
    if not _ready(root):
        raise RuntimeError('The offline Studio voice package is unavailable.')
    import numpy as np
    with _lock:
        styles = _styles(root, voice)
        second = _styles(root, mix_voice) if mix_percent and mix_voice != voice else None
        model, vocab = _engine(root)
        entries = _lexicon(root, 'gb' if voice.startswith('b') else 'us')
        speed = np.array([rate / 165], dtype=np.float32)
        buf = io.BytesIO()
        samples = 0
        with wave.open(buf, 'wb') as out:
            out.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
            for phones in _segments(text, entries):
                tokens = [vocab[c] for c in phones]
                if not 1 <= len(tokens) < len(styles):
                    raise ValueError('Unsupported Studio speech segment.')
                # Blend one length-matched style vector before inference. The
                # model produces a single waveform and keeps its normal timing.
                style = styles[len(tokens)]
                if second is not None:
                    other = second[len(tokens)]
                    ratio = mix_percent / 100
                    style = other if mix_percent == 100 else style * (1 - ratio) + other * ratio
                pcm = model.run(['waveform'], {
                    'input_ids': np.array([[0, *tokens, 0]], dtype=np.int64),
                    'style': style, 'speed': speed,
                })[0].reshape(-1)
                samples += pcm.size
                if not pcm.size or samples > MAX_SAMPLES or not np.isfinite(pcm).all():
                    raise RuntimeError('Invalid or overlong Studio speech.')
                pcm = _trim(pcm)
                out.writeframesraw((np.clip(pcm, -1, 1) * 32767).astype('<i2').tobytes())
        if not samples:
            raise ValueError('Studio speech needs English words or numbers.')
        return buf.getvalue()
