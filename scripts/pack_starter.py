"""Stage the pinned local Windows x64 starter runtime, without downloading or running it.

    python scripts/pack_starter.py --archive ../work/vulkan.zip --model ../work/qwen.gguf --output ../work/starter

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
from openpresence.starter_manifest import FILES

ARCHIVE_SHA256 = '71436f810fce3195ce5f90603184cc14da31f5401c60d1624ef8c723ff74a0cd'
LICENSES = (
    'SOURCES', 'llama.cpp', 'Qwen', 'LLVM-OpenMP', 'BoringSSL', 'cpp-httplib',
    'jsonhpp', 'subprocess', 'rotate-bits', 'xxHash',
)


def verify(path: Path, expected: str):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError(f'SHA-256 mismatch for {path.name}. Check the pinned source version.')


def pack(archive: Path, model: Path, output: Path):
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
                    shutil.copyfile(model, destination)
                else:
                    with source.open(name) as member, destination.open('xb') as stream:
                        shutil.copyfileobj(member, stream)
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
    args = parser.parse_args()
    pack(args.archive, args.model, args.output)
    print(f'Verified {len(FILES)} runtime files and included {len(LICENSES)} notices in {args.output}.')
