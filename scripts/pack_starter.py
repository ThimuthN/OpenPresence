"""Stage the pinned local Windows x64 starter runtime, without downloading or running it.

    python scripts/pack_starter.py --archive ../work/vulkan.zip --model ../work/qwen.gguf --output ../work/starter
    python scripts/pack_starter.py --variant 4b --model ../work/qwen4.gguf --output ../work/starter4

Use the exact releases in starter-licenses/LICENSE-SOURCES.txt. Updating either
requires reviewing licenses, dependencies and the per-file hash manifest.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
from openpresence.weight_check import verified
from openpresence.starter_manifest import FILES, QWEN_4B_DIGEST

ARCHIVE_SHA256 = '71436f810fce3195ce5f90603184cc14da31f5401c60d1624ef8c723ff74a0cd'
LICENSES = (
    'SOURCES', 'llama.cpp', 'Qwen', 'LLVM-OpenMP', 'BoringSSL', 'cpp-httplib',
    'jsonhpp', 'subprocess', 'rotate-bits', 'xxHash',
)


def verify(path: Path, expected: str):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError(f'SHA-256 mismatch for {path.name}. Check the pinned source version.')


def pack(archive: Path, model: Path, output: Path, *, variant='0.6b', hardlink=False, local_install=False):
    if variant not in {'0.6b', '4b'}:
        raise ValueError('Unknown model variant.')
    if model.is_symlink() or not model.is_file():
        raise ValueError('Use a regular, local GGUF file.')
    if output.exists() or output.is_symlink():
        raise FileExistsError(f'Choose a fresh output folder. Already exists: {output}')
    verify(archive, ARCHIVE_SHA256)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / 'starter'
        stage.mkdir()
        with ZipFile(archive) as source:
            # Exclude servers, RPC, additional tools and unrelated backends.
            # CPU variants are loaded dynamically to match the host processor.
            for name, digest in FILES.items():
                destination = stage / name
                if name == 'qwen.gguf':
                    if variant == '4b':
                        digest = QWEN_4B_DIGEST
                    if hardlink:
                        destination.hardlink_to(model)
                    else:
                        shutil.copyfile(model, destination)
                else:
                    with source.open(name) as member, destination.open('xb') as stream:
                        shutil.copyfileobj(member, stream)
                if local_install and name == 'qwen.gguf':
                    # The staging directory is new and private. Never copy a receipt
                    # from a source installation or rely on its file identity.
                    with destination.open('rb') as stream:
                        if not verified(stream, digest, receipts=stage):
                            raise ValueError('SHA-256 mismatch or model changed during installation.')
                else:
                    verify(destination, digest)
        for component in LICENSES:
            name = f'LICENSE-{component}.txt'
            shutil.copyfile(ROOT / 'scripts' / 'starter-licenses' / name, stage / name)
        stage.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    work = ROOT.parent / 'work'
    parser.add_argument('--archive', type=Path, default=work / 'vulkan.zip')
    parser.add_argument('--model', type=Path, default=work / 'qwen.gguf')
    parser.add_argument('--output', type=Path, default=work / 'starter')
    parser.add_argument('--variant', choices=('0.6b', '4b'), default='0.6b')
    parser.add_argument('--hardlink', action='store_true',
                        help='Share the model with its source on the same volume. Keep the source immutable.')
    parser.add_argument('--local-install', action='store_true',
                        help='Record verification on the destination NTFS volume. Omit for archives.')
    args = parser.parse_args()
    pack(args.archive, args.model, args.output, variant=args.variant, hardlink=args.hardlink,
         local_install=args.local_install)
    print(f'Verified {len(FILES)} runtime files and included {len(LICENSES)} notices in {args.output}.')
