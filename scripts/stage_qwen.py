"""Stage fixed VoiceDesign assets on explicit request, outside the application."""
import argparse
import hashlib
from pathlib import Path
import os
import time
from urllib.request import Request, urlopen

from openpresence.qwen_manifest import ASSETS, REVISION

SOURCE = f'https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign/resolve/{REVISION}'
BLOCK = 8 * 1024 * 1024


def valid(path, size, digest):
    if not path.is_file() or path.is_symlink() or path.stat().st_size != size:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == digest


def download(name, target, size, digest):
    """Resume short transfers and publish only after full SHA-256 verification."""
    part = target.with_name(target.name + '.part')
    if part.is_symlink() or (part.exists() and (not part.is_file() or part.stat().st_nlink > 1)):
        raise ValueError(f'Unsafe partial file for {name}.')
    with part.open('ab') as out:
        while out.tell() < size:
            start = out.tell()
            end = min(size, start + BLOCK) - 1
            for attempt in range(4):
                try:
                    request = Request(f'{SOURCE}/{name}', headers={
                        'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity',
                    })
                    with urlopen(request, timeout=120) as response:
                        if response.status == 206:
                            if response.headers.get('Content-Range') != f'bytes {start}-{end}/{size}':
                                raise ValueError('Unexpected download range.')
                        elif response.status != 200 or start or end + 1 != size:
                            raise ValueError('Expected a partial download.')
                        data = response.read(end - start + 2)
                        if len(data) != end - start + 1:
                            raise OSError('Incomplete download.')
                    break
                except OSError:
                    if attempt == 3:
                        raise RuntimeError(f'Download failed for {name}. Run setup again to resume.') from None
                    time.sleep(2 ** attempt)
            out.write(data)
            if size > BLOCK:
                print(f'{name} {out.tell() / size:.1%}', end='\r', flush=True)
    if not valid(part, size, digest):
        raise ValueError(f'Integrity check failed. Remove the partial file for {name} before retrying.')
    os.replace(part, target)


def stage(root, verify_only=False):
    if root.is_symlink():
        raise ValueError('Choose a regular local folder.')
    root = root.resolve()
    for name, (size, digest) in ASSETS.items():
        target = root / name
        if target.is_symlink() or target.parent.is_symlink() or not target.resolve().is_relative_to(root):
            raise ValueError(f'Unsafe target for {name}.')
        if not valid(target, size, digest):
            if verify_only or target.exists():
                raise ValueError(f'Missing or unexpected file {name}. Check the install folder.')
            target.parent.mkdir(parents=True, exist_ok=True)
            download(name, target, size, digest)
        print(f'Verified {name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='VoiceDesign add-on directory containing venv and model')
    parser.add_argument('--verify-only', action='store_true', help='Verify existing files without downloading')
    args = parser.parse_args()
    stage(args.directory / 'model', args.verify_only)
