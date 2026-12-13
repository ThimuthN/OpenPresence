"""Stage a pinned, data-only English Studio voice pack for the desktop build.

Run in the packaging environment with numpy and onnxruntime installed.
Only this explicit build step downloads assets. The application works offline.
"""
import argparse
import hashlib
import importlib.metadata
import io
from pathlib import Path
import sys
from urllib.request import urlopen
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpresence.local_voice import ASSETS, VOICES


REPO = 'https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX'
REVISION = '1939ad2a8e416c0acfeecc08a694d14ef25f2231'
MISAKI_URL = ('https://files.pythonhosted.org/packages/82/ec/'
              '0ee4110ddb54278b8f21c40a140370ae8f687036c4edf578316602697c56/'
              'misaki-0.9.4-py3-none-any.whl')
MISAKI = (3617774, '90e2eeb169786c014c429e5058d2ea6bcd02d651f2a24450ba6c9ffc0f8da15a')


def verify(data, expected):
    size, digest = expected
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Voice asset size or SHA-256 mismatch.')
    return data


def download(url, expected):
    with urlopen(url, timeout=90) as response:
        if not response.geturl().startswith('https://'):
            raise ValueError('Voice downloads require HTTPS.')
        return verify(response.read(expected[0] + 1), expected)


def notices(license_text):
    parts = [
        'OpenPresence Studio voice components',
        f'Kokoro 82M v1.0 by hexgrad, Apache License 2.0. ONNX Community conversion, '
        f'quantized ONNX graph, tokenizer and unmodified English voice vectors.\n{REPO}/tree/{REVISION}\n'
        f'Voice IDs: {", ".join(VOICES)}',
        'Misaki 0.9.4 by hexgrad, Apache License 2.0. Unmodified US and UK English gold '
        'and silver pronunciation lexicons only.\nhttps://pypi.org/project/misaki/0.9.4/',
        license_text,
    ]
    for project in ('onnxruntime', 'numpy', 'packaging', 'protobuf', 'flatbuffers'):
        dist = importlib.metadata.distribution(project)
        paths = [p for p in dist.files or () if '.dist-info/licenses/' in str(p)
                 or str(p).endswith('.dist-info/LICENSE')
                 or str(p) in ('onnxruntime/LICENSE', 'onnxruntime/ThirdPartyNotices.txt',
                               'onnxruntime/Privacy.md')]
        if not paths:
            raise RuntimeError(f'Missing distribution notices for {project}.')
        parts.append(f'{project} {dist.version} | https://pypi.org/project/{project}/{dist.version}/')
        for path in paths:
            parts.extend((str(path), path.locate().read_text(encoding='utf-8-sig')))
    return '\n\n'.join(parts) + '\n'


def stage(root, wheel=None):
    root.mkdir(parents=True, exist_ok=True)
    # Misaki itself is never installed or imported. Read only four named JSON
    # files and its license from the verified upstream wheel.
    source = verify(wheel.read_bytes(), MISAKI) if wheel else download(MISAKI_URL, MISAKI)
    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        license_text = archive.read('misaki-0.9.4.dist-info/licenses/LICENSE').decode()
        for name, expected in ASSETS.items():
            target = root / name
            if target.is_symlink():
                raise ValueError('Refusing to overwrite a linked asset.')
            if target.exists():
                verify(target.read_bytes(), expected)
                continue
            if name.startswith(('us_', 'gb_')):
                data = verify(archive.read('misaki/data/' + name), expected)
            else:
                folder = 'voices/' if name.endswith('.bin') else 'onnx/' if name.endswith('.onnx') else ''
                data = download(f'{REPO}/resolve/{REVISION}/{folder}{name}?download=true', expected)
            target.write_bytes(data)
    notice = root / 'THIRD_PARTY_VOICE.txt'
    if notice.is_symlink():
        raise ValueError('Refusing to overwrite a linked voice notice.')
    notice.write_text(notices(license_text), encoding='utf-8')
    print(f'Verified {len(ASSETS)} Studio assets including {len(VOICES)} voices and assembled runtime notices in {root}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('build/studio_voice'))
    parser.add_argument('--misaki-wheel', type=Path, help='Already downloaded Misaki 0.9.4 wheel')
    args = parser.parse_args()
    stage(args.directory, args.misaki_wheel)
