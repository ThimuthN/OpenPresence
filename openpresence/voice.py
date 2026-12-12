"""Optional on-device speech recognition and OS speech synthesis."""
import os
import io
import wave
import math
from array import array
import sys
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

_lock = threading.Lock()
_model = None
_neural_lock = threading.Lock()
_neural_pipelines = {}
NEURAL_VOICES = {'af_heart':'a','am_michael':'a','bf_emma':'b','bm_george':'b'}


def voice_available():
    return os.name == 'nt' and bool(shutil.which('powershell')) or bool(shutil.which('espeak-ng') or shutil.which('espeak'))


def synthesize(text, rate=165, provider='system', voice='af_heart'):
    if not 100 <= rate <= 300:
        raise ValueError('Speech rate must be between 100 and 300.')
    if provider == 'kokoro':
        return synthesize_neural(text, rate, voice)
    if provider != 'system':
        raise ValueError('Unsupported speech engine.')
    if not voice_available():
        raise RuntimeError('No local speech engine detected. Install eSpeak on Linux or Windows PowerShell/SAPI.')
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / 'speech.wav'
        if os.name == 'nt':
            # Text never interpolated into a script. Read from a temporary UTF-8 file.
            source = Path(folder) / 'text.txt'
            source.write_text(text, encoding='utf-8-sig')
            script = "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate=[Math]::Max(-10,[Math]::Min(10,[int][Math]::Round(([int]$env:OP_RATE-165)/15))); $s.SetOutputToWaveFile($env:OP_WAV); $s.Speak([IO.File]::ReadAllText($env:OP_TEXT)); $s.Dispose()"
            env = dict(os.environ, OP_WAV=str(output), OP_TEXT=str(source), OP_RATE=str(rate))
            cmd = ['powershell', '-NoProfile', '-NonInteractive', '-Command', script]
        else:
            env = None
            cmd = [shutil.which('espeak-ng') or shutil.which('espeak'), '-v', 'en-us', '-s', str(rate), '-w', str(output), '--stdin']
        subprocess.run(cmd, input=text.encode('utf-8') if os.name != 'nt' else None, capture_output=True, check=True, timeout=60, env=env)
        return output.read_bytes()



def synthesize_neural(text, rate, voice):
    if voice not in NEURAL_VOICES:
        raise ValueError('Choose a supported neural voice.')
    try:
        from kokoro import KPipeline
    except ImportError:
        raise RuntimeError('Install optional Kokoro speech dependencies first.') from None
    # Use CPU by default to leave VRAM available to the language model. No cloud TTS.
    lang = NEURAL_VOICES[voice]
    with _neural_lock:
        if lang not in _neural_pipelines:
            _neural_pipelines.clear()  # keep only one resident language pipeline
            _neural_pipelines[lang] = KPipeline(lang_code=lang, repo_id='hexgrad/Kokoro-82M', device='cpu')
        pipeline = _neural_pipelines[lang]
        buf = io.BytesIO()
        count = 0
        with wave.open(buf,'wb') as out:
            out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000)
            for _, _, audio in pipeline(text, voice=voice, speed=rate/165):
                if audio is None: continue
                if hasattr(audio,'detach'): audio = audio.detach().cpu().reshape(-1).tolist()
                elif hasattr(audio,'reshape'): audio = audio.reshape(-1).tolist()
                count += len(audio)
                if count > 24000*180: raise RuntimeError('Speech output is too long. Use a shorter reply.')
                def pcm(x):
                    value = float(x)
                    return int(max(-1,min(1,value))*32767) if math.isfinite(value) else 0
                samples = array('h', (pcm(x) for x in audio))
                if sys.byteorder != 'little': samples.byteswap()
                out.writeframes(samples.tobytes())
        if not count: raise RuntimeError('Neural voice returned no audio.')
        return buf.getvalue()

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


def synthesize_timed(text, rate=165, provider='system', voice='af_heart'):
    """Return WAV and optional phoneme-derived visual timing from the same audio.

    Native worker crashes/timeouts cannot take the server down. System SAPI,
    neural voices, frozen builds and missing eSpeak shared libraries use RMS.
    """
    if provider=='system' and os.name!='nt' and not getattr(sys,'frozen',False):
        import json, struct
        try:
            worker=Path(__file__).with_name('espeak_timing.py')
            result=subprocess.run([sys.executable,str(worker)],input=json.dumps({'text':text,'rate':rate},ensure_ascii=False).encode('utf-8'),capture_output=True,check=True,timeout=20)
            data=result.stdout
            size=struct.unpack_from('<I',data)[0]
            if not 1<=size<=100000 or len(data)<4+size+44:raise ValueError('Invalid timed audio.')
            wav=data[4+size:];timeline=json.loads(data[4:4+size])
            if not wav.startswith(b'RIFF') or wav[8:12]!=b'WAVE':raise ValueError('Invalid timed WAV.')
            # HTTP metadata bounded. Long utterances still get audio, with RMS fallback.
            return wav,timeline if size<=5500 else []
        except (OSError,subprocess.SubprocessError,ValueError,struct.error):
            pass
    return synthesize(text,rate,provider,voice),[]
