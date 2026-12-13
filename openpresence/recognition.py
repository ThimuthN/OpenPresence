"""Recognition model selection for source installations and private offline builds."""
import hashlib
import importlib.util
import os
from pathlib import Path
import sys


# Systran/faster-whisper-tiny.en @ 0d3d19a32d3338f10357c0889762bd8d64bbdeba
FILES = {
    'config.json': '14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5',
    'model.bin': '1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a',
    'tokenizer.json': '929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df',
    'vocabulary.txt': 'ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf',
}


def available():
    """Check packaged prerequisites cheaply. Verify model hashes on first use."""
    try:
        if importlib.util.find_spec('faster_whisper') is None:
            return False
        if not getattr(sys, 'frozen', False):
            return True
        root = Path(__file__).resolve().parents[1]
        if not all(importlib.util.find_spec(m) is not None for m in
                   ('av', 'numpy', 'ctranslate2', 'onnxruntime', 'tokenizers')):
            return False
        files = [root / 'tiny.en' / name for name in FILES]
        files.append(root / 'faster_whisper' / 'assets' / 'silero_vad_v6.onnx')
        return all(p.is_file() and not p.is_symlink() and p.stat().st_size for p in files)
    except (ImportError, OSError, ValueError):
        return False


def verified_model(root):
    for name, expected in FILES.items():
        file = root / name
        if not file.is_file() or file.is_symlink():
            raise RuntimeError('Local recognition files are missing. Check the installation.')
        with file.open('rb') as data:
            if hashlib.file_digest(data, 'sha256').hexdigest() != expected:
                raise RuntimeError('Local recognition files failed verification.')
    return str(root)


def load_recognizer(factory):
    if getattr(sys, 'frozen', False):
        model = verified_model(Path(__file__).resolve().parents[1] / 'tiny.en')
        return factory(model, device='cpu', compute_type='int8', local_files_only=True)
    return factory(os.getenv('OPENPRESENCE_STT_MODEL', 'base'), device='cpu', compute_type='int8')
