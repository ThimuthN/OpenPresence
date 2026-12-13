"""Optional, pinned Windows runtime. No listener, remote fallback or downloaded code."""
import asyncio
import codecs
import hashlib
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from .starter_manifest import FILES

ROOT = Path(__file__).resolve().parents[1] / 'starter'
EXE = 'llama-completion.exe'
MODEL = 'qwen.gguf'
END = '[end of text]'


def available():
    return (sys.platform == 'win32' and getattr(sys, 'frozen', False)
            and (ROOT / EXE).is_file() and (ROOT / MODEL).is_file())


_model_lock = threading.Lock()
_verified_model = None


def verify_model():
    # Weights are large. Rehash if the installed file changes. Executable code is
    # always checked on launch. This does not replace signed distribution.
    global _verified_model
    with _model_lock:
        path = ROOT / MODEL
        info = path.stat()
        identity = (path, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        if identity != _verified_model:
            with path.open('rb') as file:
                if hashlib.file_digest(file, 'sha256').hexdigest() != FILES[MODEL]:
                    raise RuntimeError('Model verification failed. Reinstall from a trusted copy.')
            _verified_model = identity


def warmup():
    try:
        if available() and not (ROOT / MODEL).is_symlink():
            verify_model()
    except (OSError, RuntimeError):
        # The selected provider reports problems on use, leaving other engines usable.
        pass


def verify():
    # ggml discovers DLLs in the executable directory at runtime.
    if not available() or ROOT.is_symlink() or getattr(ROOT, 'is_junction', lambda: False)():
        raise RuntimeError('This build has no included model. Choose a local engine.')
    for path in ROOT.iterdir():
        if path.suffix.lower() in {'.exe', '.dll'} and path.name not in FILES:
            raise RuntimeError('Unexpected file in the included runtime. Reinstall from a trusted copy.')
    for name, digest in FILES.items():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError('Included model files are missing or unsafe. Reinstall the application.')
        if name == MODEL:
            verify_model()
            continue
        with path.open('rb') as file:
            if hashlib.file_digest(file, 'sha256').hexdigest() != digest:
                raise RuntimeError('Included model verification failed. Reinstall from a trusted copy.')


def format_prompt(messages):
    # Keep literal special tokens in user-controlled text out of the ChatML framing.
    parts = []
    for message in messages:
        role = message['role']
        if role not in ('system', 'assistant', 'user'):
            raise ValueError('Invalid role.')
        content = message['content'].replace('<|', '< |')
        parts.append(f'<|im_start|>{role}\n{content}<|im_end|>\n')
    parts.append('<|im_start|>assistant\n<think>\n\n</think>\n\n')
    prompt = ''.join(parts).encode('utf-8')
    # A byte-level bound leaves space for the completion, including non-Latin input.
    if len(prompt) > 15360:
        raise ValueError('Text exceeds the included model’s context. Shorten the chat or use a larger local model.')
    return prompt


def launch(prompt):
    system = Path(os.environ['SystemRoot'])
    env = {k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP','LOCALAPPDATA','USERPROFILE') if k in os.environ}
    env['PATH'] = str(system / 'System32')
    return subprocess.Popen(
        [ROOT / EXE, '-m', ROOT / MODEL, '-c', '16384', '-n', '384',
         '--no-display-prompt', '--simple-io', '--no-conversation', '--no-warmup',
         '--no-escape', '--color', 'off', '--log-colors', 'off', '--temp', '0.45', '-f', prompt],
        cwd=ROOT, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


async def stream(messages):
    prompt = format_prompt(messages)
    try:
        await asyncio.to_thread(verify)
        with tempfile.TemporaryDirectory(prefix='openpresence-') as temp:
            # Keep personal text out of process arguments. Remove it as soon as generation starts.
            path = Path(temp) / 'input.txt'
            path.write_bytes(prompt)
            proc = launch(path)
            try:
                decoder = codecs.getincrementaldecoder('utf-8')('replace')
                pending = ''
                while data := await asyncio.to_thread(proc.stdout.read1, 4096):
                    if path is not None:
                        path.unlink(missing_ok=True)
                        path = None
                    pending += decoder.decode(data)
                    # Only hold back partial end markers, including their leading space.
                    cut = pending.rfind('[')
                    if cut >= 0 and END.startswith(pending[cut:].rstrip()):
                        cut = len(pending[:cut].rstrip())
                    else:
                        cut = len(pending.rstrip())
                    if cut:
                        yield pending[:cut]
                        pending = pending[cut:]
                if await asyncio.to_thread(proc.wait):
                    raise RuntimeError('Local generation failed. Check available memory and the x64 Visual C++ runtime.')
                tail = (pending + decoder.decode(b'', final=True)).rstrip().removesuffix(END).rstrip()
                if tail:
                    yield tail
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                proc.stdout.close()
    except OSError:
        raise RuntimeError('Cannot start the included model. Check the application files and Windows runtime.') from None
