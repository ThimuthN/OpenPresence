"""Opt-in local Qwen3-TTS. No listening port, downloads or audio files."""
import asyncio
import base64
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import subprocess
import threading
from time import monotonic
import wave

from .qwen_manifest import ASSETS
from .weight_check import verified
from .speech_work import SpeechBusy, synthesis_worker

PRESETS = {
    'qd_warm': 'An adult woman with a warm, soft US English voice. Speak casually to a friend beside you. Relaxed pace, light smile, easy flowing rhythm and gentle emphasis on the key words.',
    'qd_bright': 'A young adult woman with a bright, lively American voice, playful and quick with a little smile. Keep the energy natural and intimate, like sharing good news with a friend.',
    'qd_calm': 'An adult man with a mellow mid-low British English voice. Speak gently and clearly, with a relaxed rhythm, a little texture, and a reassuring conversational tone.',
    'qd_direct': 'An adult man with a clear, warm American voice. A friendly colleague speaking at a brisk natural pace, with small pauses and confident emphasis on the important detail.',
}
SAMPLE_RATE = 24000
MAX_AUDIO = SAMPLE_RATE * 2 * 180
LOAD_TIMEOUT = 300  # One budget for checking weights, another for loading CUDA.
STALL_TIMEOUT = 90
RENDER_TIMEOUT = 360
_lock = threading.RLock()
_ready = threading.Event()
_closing = threading.Event()
_process = None
_idle = None


class VoiceError(RuntimeError):
    """Messages are safe to show in the client."""


def _paths():
    setting = os.environ.get('OPENPRESENCE_QWEN_TTS_DIR', '').strip()
    if not setting or not Path(setting).is_absolute():
        return None
    root = Path(setting)
    python = root / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    return python, root / 'model'


def available_voices():
    paths = _paths()
    if paths is None:
        return []
    python, model = paths
    try:
        if python.is_file() and Path(__file__).with_name('qwen_worker.py').is_file() and all((model / k).stat().st_size == size for k, (size, _) in ASSETS.items()):
            return list(PRESETS)
    except OSError:
        pass
    return []


def verify_model(model, cancelled=None, *, quick=False):
    model = model.resolve()
    for name, (size, expected) in ASSETS.items():
        path = model / name
        if (path.is_symlink() or path.parent.is_symlink() or not path.resolve().is_relative_to(model)
                or not path.is_file() or path.stat().st_size != size):
            raise VoiceError('A VoiceDesign file is missing or the wrong size. Run the setup check.')
        with path.open('rb') as stream:
            receipts = model.parent if quick and path.suffix == '.safetensors' else None
            if not verified(stream, expected, cancelled, receipts=receipts):
                if cancelled is not None and cancelled.is_set():
                    return
                raise VoiceError('VoiceDesign failed its file check. Restore the verified model files.')


def _stop():
    global _process, _idle
    _ready.clear()
    if _idle:
        _idle.cancel()
        _idle = None
    if _process:
        proc, _process = _process, None
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=10)
        proc.stdin.close()
        proc.stdout.close()


def close():
    _closing.set()
    try:
        with _lock:
            _stop()
    finally:
        _closing.clear()


def ready():
    """Check the worker handshake without waiting for startup or a speaking turn."""
    proc = _process
    return bool(proc and _ready.is_set() and proc.poll() is None and proc is _process
                and not _closing.is_set())


def _expire():
    with _lock:
        # A previous timer may already be waiting for the lock.
        if _idle is threading.current_thread():
            _stop()


def _worker_env(root):
    # The add-on is installed separately. Do not pass app credentials, bootstrap
    # tokens or the rest of the user's environment through to its dependencies.
    keep = {'PATH', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT', 'SYSTEMDRIVE',
            'TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA',
            'CUDA_VISIBLE_DEVICES', 'CUDA_PATH', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS'}
    return dict({k: v for k, v in os.environ.items() if k.upper() in keep},
                HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                HF_HOME=str(root / 'hf'), TORCH_HOME=str(root / 'torch'),
                CUDA_CACHE_PATH=str(root / 'kernels'), XDG_CACHE_HOME=str(root / 'cache'))


def _start(cancelled):
    global _process
    if ready():
        return _process
    _stop()
    paths = _paths()
    if not paths or not paths[0].is_file():
        raise VoiceError('Install the optional VoiceDesign runtime and restart OpenPresence.')
    python, model = paths
    # Check cancellation and the verification budget between 4 MiB reads.
    deadline = monotonic() + LOAD_TIMEOUT

    class Check:
        @staticmethod
        def is_set():
            if cancelled.is_set() or _closing.is_set():
                return True
            if monotonic() >= deadline:
                raise VoiceError('VoiceDesign file verification timed out. Check local storage and retry.')
            return False

    verify_model(model, Check, quick=os.environ.get('OPENPRESENCE_QWEN_QUICK_START') == '1')
    if Check.is_set():
        return None
    worker = Path(__file__).with_name('qwen_worker.py')
    env = _worker_env(model.parent)
    _process = subprocess.Popen(
        [str(python), '-I', '-u', str(worker), str(model)], cwd=model.parent,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), env=env,
    )
    with _watch(_process, cancelled, loading=True):
        message = _reply(_process)
        if not isinstance(message, dict) or message.get('ready') is not True or len(message) != 1:
            raise VoiceError('VoiceDesign did not confirm startup. Check its installation.')
    _ready.set()
    return _process


def _reply(proc):
    line = proc.stdout.readline(524289)
    if not line or len(line) > 524288 or not line.endswith(b'\n'):
        raise VoiceError('VoiceDesign stopped. Check the CUDA runtime and available GPU memory.')
    response = json.loads(line)
    if isinstance(response, dict) and 'error' in response:
        if response['error'] == 'memory':
            raise VoiceError('VoiceDesign ran out of GPU memory. Free GPU memory or select Studio.')
        if response['error'] == 'cuda':
            raise VoiceError('VoiceDesign needs a compatible NVIDIA CUDA device and runtime.')
        raise VoiceError('VoiceDesign failed locally. Check its installation or select Studio.')
    return response


@contextmanager
def _watch(proc, cancelled, *, loading=False):
    # A blocking pipe read needs a separate thread to interrupt a hung worker.
    # Loading never consumes a request's budget. Audio progress resets the
    # stall timer, but a stream of tiny packets cannot keep the worker forever.
    finished, timeout = threading.Event(), threading.Event()
    end = monotonic() + (LOAD_TIMEOUT if loading else RENDER_TIMEOUT)
    deadline = end if loading else min(end, monotonic() + STALL_TIMEOUT)

    def progress():
        nonlocal deadline
        deadline = min(end, monotonic() + STALL_TIMEOUT)

    def watch():
        while not finished.wait(.1):
            if _closing.is_set() or cancelled.is_set():
                # Allow an in-flight chunk to acknowledge stop and stay warm.
                if not loading and not _closing.is_set() and finished.wait(1):
                    return
                break
            if monotonic() >= deadline:
                timeout.set()
                break
        else:
            return
        if not finished.is_set() and proc.poll() is None:
            proc.kill()

    monitor = threading.Thread(target=watch, daemon=True)
    monitor.start()
    try:
        yield progress
    finally:
        finished.set()
        monitor.join(timeout=1)
        if timeout.is_set():
            stage = 'startup' if loading else 'synthesis'
            raise VoiceError(f'VoiceDesign {stage} timed out. Check local resources and retry.') from None


def _release_later():
    global _idle
    if _process is None:
        return
    # The explicit GPU launcher reserves memory for a longer conversation.
    seconds = 1800 if os.environ.get('OPENPRESENCE_QWEN_PRELOAD') == '1' else 300
    _idle = threading.Timer(seconds, _expire)
    _idle.daemon = True
    _idle.start()


def warmup():
    """Called only by an explicitly opted-in launcher."""
    with _lock:
        if ready():
            return True
        if not available_voices() or _closing.is_set():
            return False
        try:
            if not _start(threading.Event()) or not ready():
                _stop()
                return False
            _release_later()
            return True
        except (VoiceError, OSError, ValueError, subprocess.SubprocessError):
            _stop()
            return False


def prepare(voice, design):
    # A real request has priority. Don't queue or interrupt other preparation.
    if not _lock.acquire(blocking=False):
        return False
    try:
        request = {'prepare': True, 'instruct': (design or '').strip() or PRESETS[voice]}
        _render(request, None, threading.Event())
        return ready()
    except (VoiceError, OSError):
        return False  # Actual playback reports failures to the user.
    finally:
        _lock.release()


def _render(request, emit, cancelled):
    global _idle
    # A cancelled client must release its synthesis slot even if an independent
    # background preload is still reading weights from slow storage.
    while not _lock.acquire(timeout=.1):
        if cancelled.is_set() or _closing.is_set():
            return
    try:
        if _idle:
            _idle.cancel()
            _idle = None
        try:
            if cancelled.is_set() or _closing.is_set():
                _release_later()
                return
            proc = _start(cancelled)
            if not proc or cancelled.is_set() or _closing.is_set():
                _release_later()
                return
            with _watch(proc, cancelled) as progress:
                proc.stdin.write(json.dumps(request).encode() + b'\n')
                proc.stdin.flush()
                packets = total = 0
                while True:
                    data = _reply(proc)
                    if data == {'done': True}:
                        if emit is not None and not total and not cancelled.is_set():
                            raise VoiceError('VoiceDesign returned no audio. Try a shorter sentence.')
                        break
                    if emit is None:
                        raise VoiceError('Unexpected speech during preparation.')
                    pcm = base64.b64decode(data['pcm'], validate=True)
                    total += len(pcm)
                    packets += 1
                    if not pcm or len(pcm) % 2 or total > MAX_AUDIO or packets > 12000:
                        raise VoiceError('Invalid or too much audio from VoiceDesign.')
                    progress()
                    if not cancelled.is_set():
                        emit(pcm)
                    # Pull one chunk at a time. Cancellation leaves a warm model for the next turn.
                    proc.stdin.write(b'stop\n' if cancelled.is_set() else b'next\n')
                    proc.stdin.flush()
        except Exception as exc:
            _stop()
            if cancelled.is_set() or _closing.is_set():
                return
            if isinstance(exc, VoiceError):
                raise
            raise VoiceError('VoiceDesign could not run. Check the local installation.') from None
        _release_later()
    finally:
        _lock.release()


def _request(text, voice, design):
    if voice not in PRESETS or not 1 <= len(text.strip()) <= 3000:
        raise ValueError('Choose a VoiceDesign voice and enter 1 to 3,000 characters.')
    return {'text': text, 'instruct': (design or '').strip() or PRESETS[voice]}


def synthesize(text, voice, design=None, cancelled=None):
    """A complete WAV is required for the review and approval flow."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'NONE'))
        _render(_request(text, voice, design), wav.writeframesraw, cancelled or threading.Event())
    return buf.getvalue()


async def reviewed_wav(text, voice, design, receive):
    """Stop private preparation if the host edits, revokes or closes the call."""
    cancelled = threading.Event()

    async def watch_disconnect():
        # FastAPI already consumed the request body. The bounded request
        # middleware forwards disconnects after replaying that body.
        while (await receive())['type'] != 'http.disconnect':
            pass
        cancelled.set()

    watcher = asyncio.create_task(watch_disconnect())
    try:
        audio = await synthesis_worker.run(synthesize, text, voice, design, cancelled)
        return None if cancelled.is_set() else audio
    finally:
        cancelled.set()
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


async def events(text, voice, design):
    """Private playback. Cancel work when the client disconnects."""
    loop = asyncio.get_running_loop()
    stopped = threading.Event()
    # The worker caps each request at MAX_AUDIO even if the reader stalls.
    queue = asyncio.Queue()

    def send(item):
        if not stopped.is_set():
            loop.call_soon_threadsafe(queue.put_nowait, item)

    async def render():
        try:
            await synthesis_worker.run(_render, _request(text, voice, design), send, stopped)
            send({'done': True})
        except (SpeechBusy, VoiceError) as exc:
            send({'error': str(exc)})
        except Exception:
            send({'error': 'Unable to generate speech. Try a shorter phrase.'})

    task = asyncio.create_task(render())
    try:
        while True:
            item = await queue.get()
            if isinstance(item, dict):
                yield json.dumps(item) + '\n'
                return
            yield json.dumps({'pcm': base64.b64encode(item).decode('ascii')}) + '\n'
    finally:
        stopped.set()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
