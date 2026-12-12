"""Optional on-device speech recognition and OS speech synthesis."""
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

_lock = threading.Lock()
_model = None


def voice_available():
    return os.name == 'nt' and bool(shutil.which('powershell')) or bool(shutil.which('espeak-ng') or shutil.which('espeak'))


def synthesize(text):
    if not voice_available():
        raise RuntimeError('No local speech engine detected. Install eSpeak on Linux or Windows PowerShell/SAPI.')
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / 'speech.wav'
        if os.name == 'nt':
            # Text never interpolated into a script. Read from a temporary UTF-8 file.
            source = Path(folder) / 'text.txt'
            source.write_text(text, encoding='utf-8-sig')
            script = "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile($env:OP_WAV); $s.Speak([IO.File]::ReadAllText($env:OP_TEXT)); $s.Dispose()"
            env = dict(os.environ, OP_WAV=str(output), OP_TEXT=str(source))
            cmd = ['powershell', '-NoProfile', '-NonInteractive', '-Command', script]
        else:
            env = None
            cmd = [shutil.which('espeak-ng') or shutil.which('espeak'), '-v', 'en-us', '-s', '165', '-w', str(output), '--stdin']
        subprocess.run(cmd, input=text.encode('utf-8') if os.name != 'nt' else None, capture_output=True, check=True, timeout=60, env=env)
        return output.read_bytes()


def transcribe(audio: bytes):
    global _model
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError('Install requirements-voice.txt to enable local transcription.') from None
    with _lock, tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'recording'
        path.write_bytes(audio)
        if _model is None:
            _model = WhisperModel(os.getenv('OPENPRESENCE_STT_MODEL', 'base'), device='cpu', compute_type='int8')
        segments, _ = _model.transcribe(str(path), vad_filter=True, beam_size=1)
        return ' '.join(s.text.strip() for s in segments).strip()
