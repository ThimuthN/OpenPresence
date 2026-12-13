"""Explicitly stage KittenTTS Nano 0.8 for an optional local Studio build.

The supplied directory should be outside the repository. With --source,
read the pinned ONNX, voices.npz and KittenTTS LICENSE entirely offline.
"""
import argparse
import hashlib
import io
from pathlib import Path
import sys
from urllib.request import urlopen
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpresence.kitten_voice import ASSETS, MODEL


REPO = 'https://huggingface.co/KittenML/kitten-tts-nano-0.8-int8'
REVISION = '84781d74e29ee25217551556398b42f80593a813'
CODE = '0c61f684b54fe962e4b7c2fa0285ed75f64ad402'
LICENSE = f'https://raw.githubusercontent.com/KittenML/KittenTTS/{CODE}/LICENSE'
SOURCES = {
    MODEL: ASSETS[MODEL],
    'voices.npz': (3278902, '8aa7cee235abb0739cb51e6559685f65a4dacd95568833d05699b1633f519b3f'),
    'LICENSE': (10394, '787aa312b93eee80b636f35652469df29efdb7582239d6a9c088467555a3c7fd'),
}
MEMBERS = {'kt_jasper.bin': 'expr-voice-2-m.npy', 'kt_bella.bin': 'expr-voice-2-f.npy'}


def verify(data, expected):
    size, digest = expected
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Kitten voice asset size or SHA-256 mismatch.')
    return data


def fetch(name, source):
    expected = SOURCES[name]
    limit = expected[0] + 1
    if source is not None:
        with (source / name).open('rb') as file:
            return verify(file.read(limit), expected)
    url = LICENSE if name == 'LICENSE' else f'{REPO}/resolve/{REVISION}/{name}'
    with urlopen(url, timeout=90) as response:
        if not response.geturl().startswith('https://'):
            raise ValueError('HTTPS required for Kitten files.')
        return verify(response.read(limit), expected)


def stage(directory, source=None):
    model = fetch(MODEL, source)
    license_text = fetch('LICENSE', source)
    files = {MODEL: model}
    # Exact archive hash first. These two known NPY members have a 128-byte
    # header and 400 x 256 little-endian floats. Never deserialize an object.
    with zipfile.ZipFile(io.BytesIO(fetch('voices.npz', source))) as archive:
        for name, member in MEMBERS.items():
            if archive.getinfo(member).file_size != 128 + ASSETS[name][0]:
                raise ValueError('Unexpected voice data length.')
            files[name] = verify(archive.read(member)[128:], ASSETS[name])
    files['THIRD_PARTY_KITTEN.txt'] = (
        'KittenTTS Nano 0.8 int8 by KittenML, Apache License 2.0.\n'
        f'{REPO}/tree/{REVISION}\n'
        'Original graph. Jasper and Bella voice vectors extracted from voices.npz '
        'without NPY headers. Adapted tokenization, pronunciation and pacing.\n'
        f'https://github.com/KittenML/KittenTTS/tree/{CODE}\n'
        'Uses the Studio pack pronunciation dictionaries and runtime. '
        'See THIRD_PARTY_VOICE.txt in studio_voice.\n\n'
    ).encode() + license_text
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        target = directory / name
        if target.is_symlink():
            raise ValueError('Refusing to overwrite linked files.')
        if target.exists():
            with target.open('rb') as file:
                if file.read(len(data) + 1) != data:
                    raise ValueError(f'{name} differs. Choose a fresh staging directory.')
        else:
            with target.open('xb') as file:
                file.write(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--source', type=Path, help='Local folder with the three official source files')
    args = parser.parse_args()
    stage(args.directory, args.source)
