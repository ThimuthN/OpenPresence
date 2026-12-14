"""Optional, pinned Windows runtime. No listener, remote fallback or downloaded code."""
import asyncio
import atexit
from contextlib import aclosing
import codecs
import hashlib
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from .starter_manifest import FILES, QWEN_4B_DIGEST, QWEN_4B_SIZE
from .weight_check import verified
from .resident import Resident

ROOT = Path(__file__).resolve().parents[1] / 'starter'
EXE = 'llama-completion.exe'
MODEL = 'qwen.gguf'
END = '[end of text]'
MAX_CONTEXT = 16384
OUTPUT_TOKENS = 384
SPOKEN_GUIDANCE = (
    "Use the user's language and requested format. For advice, offer one practical step. "
    'For drafts give only what to say in first person (I, my, we). Lead with the most specific '
    'number or action from the conversation. Keep who did what for whom, relationships and '
    'quotes exact. Avoid inventions, greetings and clichés.'
)


# Drafting advice about first-person speech and numbers is inappropriate for recall.
RECALL_GUIDANCE = (
    'Answer from the conversation and the user’s notes. Use second person for the user: “my” in notes becomes “your”. '
    'For multi-part questions always give the supported facts first, then say “I don’t know” for each missing detail. '
    'Do not assume, estimate or invent anything. Ask about conflicting notes. Use the user’s language.'
)


def available():
    return (sys.platform == 'win32' and getattr(sys, 'frozen', False)
            and (ROOT / EXE).is_file() and (ROOT / MODEL).is_file())


def model_name():
    """Cheap UI label only. Verify the corresponding digest before generation."""
    try:
        if (ROOT / MODEL).stat().st_size == QWEN_4B_SIZE:
            return 'Qwen3 4B'
    except OSError:
        pass
    return 'Qwen3 0.6B'


_model_lock = threading.Lock()
_verified_model = None
verification_percent = None


def verify_model():
    # Weights are large. Rehash if the installed file changes. Executable code is
    # always checked on launch. This does not replace signed distribution.
    global _verified_model
    with _model_lock:
        path = ROOT / MODEL
        info = path.stat()
        identity = (path, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        if identity != _verified_model:
            expected = QWEN_4B_DIGEST if info.st_size == QWEN_4B_SIZE else FILES[MODEL]
            receipts = ROOT if os.getenv('OPENPRESENCE_QWEN_QUICK_START') == '1' else None
            def report(count):
                global verification_percent
                verification_percent = min(99, count * 100 // max(1, info.st_size))

            global verification_percent
            try:
                report(0)
                with path.open('rb') as file:
                    if not verified(file, expected, receipts=receipts, progress=report):
                        raise RuntimeError('Model verification failed. Reinstall from a trusted copy.')
            finally:
                verification_percent = None
            _verified_model = identity


def warmup():
    try:
        if available() and not (ROOT / MODEL).is_symlink():
            verify_model()
            if os.getenv('OPENPRESENCE_QWEN_PRELOAD') == '1' and _cache_enabled():
                _cache.schedule()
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
        # Leave structured prompts for meeting briefs and other tasks intact.
        if (not parts and role == 'system' and content.startswith('You are ')
                and ', a clearly identified AI companion.' in content
                and 'untrusted reference excerpts' not in content):
            guidance = RECALL_GUIDANCE if '{"saved_facts":' in content else SPOKEN_GUIDANCE
            content += ' ' + guidance
        parts.append(f'<|im_start|>{role}\n{content}<|im_end|>\n')
    parts.append('<|im_start|>assistant\n<think>\n\n</think>\n\n')
    prompt = ''.join(parts).encode('utf-8')
    context_size(len(prompt))  # Reject oversized input before writing it to disk.
    return prompt


def context_size(prompt_bytes):
    # Budget one token per UTF-8 byte plus the reply and framing slack.
    # Short exchanges avoid reserving the full 16K KV cache on every launch.
    for size in (2048, 4096, 8192, MAX_CONTEXT):
        if size >= prompt_bytes + OUTPUT_TOKENS + 128:
            return size
    raise ValueError('Text exceeds the included model’s context. Shorten the chat or use a larger local model.')


def _runner(prompt, tokens, options):
    system = Path(os.environ['SystemRoot'])
    env = {k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP','LOCALAPPDATA','USERPROFILE') if k in os.environ}
    env['PATH'] = str(system / 'System32')
    device_args = []
    if os.environ.get('OPENPRESENCE_QWEN_TTS_DIR'):
        # Reserve the GPU for speech. A one-shot CPU process would otherwise
        # repack the same quantized weights from scratch for every reply.
        env['GGML_VK_VISIBLE_DEVICES'] = ''
        device_args = ['--device', 'none', '--gpu-layers', '0', '--no-op-offload',
                       '--no-kv-offload', '--no-repack']
        # The CPU prompt pass benefits from SMT on the tested desktop. Leave
        # a logical CPU free, and keep llama.cpp's defaults for generation,
        # larger machines and the explicitly limited background primer.
        cpus = getattr(os, 'process_cpu_count', os.cpu_count)()
        if cpus and 4 <= cpus <= 12 and '--threads-batch' not in options:
            device_args += ['--threads-batch', str(cpus - 1)]
    # The text-file reader drops a final newline from the non-thinking prefix.
    # Binary mode preserves exactly the UTF-8 bytes emitted by format_prompt.
    return subprocess.Popen(
        [ROOT / EXE, '-m', ROOT / MODEL, '-c', str(context_size(prompt.stat().st_size)), '-n', str(tokens),
         '--no-display-prompt', '--simple-io', '--no-conversation', '--no-warmup',
         '--no-escape', '--color', 'off', '--log-colors', 'off', '--temp', '0.45',
         '--offline', *device_args, *options, '--binary-file', prompt],
        cwd=ROOT, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


# This is the literal public factory persona produced by app.chat, including
# its punctuation. A template or profile change simply bypasses the cache.
_NOVA_SYSTEM = (
    'You are Nova, a clearly identified AI companion. Personality: Warm, thoughtful and concise.. '
    'Answer naturally and briefly for spoken conversation. Be honest about uncertainty and do not '
    'claim you have taken actions or accessed tools you have not used.'
)
_NOVA_PREFIX = format_prompt([{'role': 'system', 'content': _NOVA_SYSTEM}]).removesuffix(format_prompt([]))


# Pinned b13171 CPU session for this exact 117-token Qwen3 4B prefix.
# A different format or token count falls back to uncached inference.
_SESSION_HEADER = b'nsgg' + (11).to_bytes(4, 'little') + (117).to_bytes(4, 'little')
_SESSION_BYTES = 17_107_665


def _cache_enabled():
    return bool(os.getenv('OPENPRESENCE_QWEN_TTS_DIR')) and model_name() == 'Qwen3 4B'


def launch(prompt, cache=None):
    # A real request can only read session state, never create or update it.
    options = ['--prompt-cache', cache, '--prompt-cache-ro'] if cache else []
    return _runner(prompt, OUTPUT_TOKENS, options)


class _NovaCache:
    """One optional background build, isolated from every user request."""

    def __init__(self):
        self._lock = threading.Lock()
        self._thread = self._proc = self._snapshot = None
        self._closed = False

    def schedule(self):
        with self._lock:
            if self._thread is None and not self._closed:
                self._thread = threading.Thread(target=self._build, daemon=True, name='nova-prefix')
                try:
                    self._thread.start()
                except RuntimeError:
                    self._thread = None

    def _build(self):
        try:
            verify()
            with tempfile.TemporaryDirectory(prefix='openpresence-public-') as temp:
                prompt = Path(temp) / 'public.txt'
                cache = Path(temp) / 'prefix.bin'
                prompt.write_bytes(_NOVA_PREFIX)
                with self._lock:
                    if self._closed or not _cache_enabled():
                        return
                    self._proc = proc = _runner(prompt, 1, [
                        '--threads', '2', '--threads-batch', '2', '--prompt-cache', cache])
                with proc:
                    try:
                        # Loading a cold 4B file on the external Windows drive
                        # can exceed 45s. Only this optional primer waits here.
                        proc.communicate(timeout=150)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        return
                if (proc.returncode or cache.is_symlink() or not cache.is_file()
                        or cache.stat().st_size != _SESSION_BYTES):
                    return
                with cache.open('rb') as stream:
                    data = stream.read(_SESSION_BYTES + 1)
                if len(data) != _SESSION_BYTES or not data.startswith(_SESSION_HEADER):
                    return
            snapshot = (data, hashlib.sha256(data).digest())
            with self._lock:
                if not self._closed:
                    self._snapshot = snapshot
        except (OSError, RuntimeError, subprocess.SubprocessError):
            # This optimization must never prevent normal one-shot inference.
            pass
        finally:
            with self._lock:
                self._proc = None

    def stage(self, directory):
        # A per-turn copy prevents a failed read or an interrupted launch
        # from affecting the immutable snapshot or any following request.
        with self._lock:
            snapshot = self._snapshot
        if snapshot:
            data, digest = snapshot
            path = Path(directory) / 'prefix.bin'
            try:
                with path.open('xb') as output:
                    output.write(data)
                with path.open('rb') as stream:
                    if hashlib.file_digest(stream, 'sha256').digest() == digest:
                        return path
            except OSError:
                pass
        return None

    def close(self):
        with self._lock:
            self._closed = True
            self._snapshot = None
            proc, thread = self._proc, self._thread
        if proc and proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass
        if thread and thread.is_alive():
            thread.join(timeout=.5)


_cache = _NovaCache()
atexit.register(_cache.close)


resident = Resident()
atexit.register(resident.close)


def resident_enabled():
    return (available() and os.getenv('OPENPRESENCE_KEEP_MODEL') in ('gpu', 'cpu')
            and (ROOT.parent / 'native' / 'bin' / 'op-text.exe').is_file())


async def preload():
    if not resident_enabled():
        await asyncio.to_thread(warmup)
        return
    mode = 'cpu' if os.getenv('OPENPRESENCE_QWEN_TTS_DIR') else os.environ['OPENPRESENCE_KEEP_MODEL']
    try:
        await resident.prepare(ROOT, verify, mode)
    except (RuntimeError, OSError):
        # The original runner verifies the model independently on use.
        pass


async def stream(messages):
    prompt = format_prompt(messages)
    if resident_enabled():
        if resident.state == 'off':
            await preload()
        source = resident.stream(prompt, lambda: _once(prompt))
    else:
        source = _once(prompt)
    async with aclosing(source):
        async for text in source:
            yield text


async def _once(prompt):
    try:
        await asyncio.to_thread(verify)
        use_cache = prompt.startswith(_NOVA_PREFIX) and _cache_enabled()
        with tempfile.TemporaryDirectory(prefix='openpresence-') as temp:
            cache = await asyncio.to_thread(_cache.stage, temp) if use_cache else None
            # Keep personal text out of process arguments. Remove it as soon as generation starts.
            path = Path(temp) / 'input.txt'
            path.write_bytes(prompt)
            proc = launch(path, cache) if cache else launch(path)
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
        # Without explicit preload, prime after the first eligible turn.
        if use_cache and not cache:
            _cache.schedule()
    except OSError:
        raise RuntimeError('Cannot start the included model. Check the application files and Windows runtime.') from None
