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
from . import local_voice, kitten_voice, qwen_voice
from .audio_input import decode_recording
from .neural_timing import segment_poses, finish_poses

_lock = threading.Lock()
_model = None
_neural_lock = threading.Lock()
_neural_pipelines = {}
NEURAL_VOICES = {'af_heart':'a','am_michael':'a','bf_emma':'b','bm_george':'b'}


def validate_selection(provider, voice, mix_voice, mix_percent):
    if (provider == 'qwen') != (voice in qwen_voice.PRESETS):
        raise ValueError('Choose a voice for the selected speech engine.')
    if (provider == 'kitten') != (voice in kitten_voice.VOICES):
        raise ValueError('Choose a voice for the selected speech engine.')
    if provider == 'kokoro' and voice not in NEURAL_VOICES:
        raise ValueError('Choose a voice supported by the optional Kokoro engine.')
    if provider != 'studio' and (mix_voice is not None or mix_percent):
        raise ValueError('Voice blending requires Studio.')
    local_voice.validate_mix(voice, mix_voice, mix_percent)


def voice_available():
    return os.name == 'nt' and bool(shutil.which('powershell')) or bool(shutil.which('espeak-ng') or shutil.which('espeak'))


def synthesize(text, rate=165, provider='system', voice='af_heart', mix_voice=None, mix_percent=0, voice_design=None):
    validate_selection(provider, voice, mix_voice, mix_percent)
    if not 100 <= rate <= 300:
        raise ValueError('Speech rate must be between 100 and 300.')
    if provider == 'kokoro':
        return synthesize_neural(text, rate, voice)
    if provider == 'studio':
        return local_voice.synthesize(text, rate, voice, mix_voice, mix_percent)
    if provider == 'qwen':
        return qwen_voice.synthesize(text, voice, voice_design)
    if provider == 'kitten':
        return kitten_voice.synthesize(text, rate, voice)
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
    return _synthesize_neural(text, rate, voice, timing=False)[0]


def _synthesize_neural(text, rate, voice, timing):
    if not 100 <= rate <= 300:
        raise ValueError('Speech rate must be between 100 and 300.')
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
        poses = []
        timing_valid = timing
        with wave.open(buf,'wb') as out:
            out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000)
            for result in pipeline(text, voice=voice, speed=rate/165):
                _, phones, audio = result
                if audio is None: continue
                # Do not materialize an unexpectedly large tensor as Python objects.
                size = audio.numel() if hasattr(audio,'numel') else (audio.size if isinstance(getattr(audio,'size',None),int) else len(audio))
                if size > 24000*180-count:
                    raise RuntimeError('Speech output is too long. Use a shorter reply.')
                if hasattr(audio,'detach'): audio = audio.detach().cpu().reshape(-1).tolist()
                elif hasattr(audio,'reshape'): audio = audio.reshape(-1).tolist()
                if not len(audio): continue
                if timing_valid:
                    segment = segment_poses(phones,getattr(result,'pred_dur',None),getattr(getattr(pipeline,'model',None),'vocab',None),len(audio),count)
                    if segment is None or len(poses)+len(segment)>4096:
                        timing_valid = False
                        poses.clear()
                    else:
                        poses.extend(segment)
                count += len(audio)
                if count > 24000*180: raise RuntimeError('Speech output is too long. Use a shorter reply.')
                def pcm(x):
                    value = float(x)
                    return int(max(-1,min(1,value))*32767) if math.isfinite(value) else 0
                samples = array('h', (pcm(x) for x in audio))
                if sys.byteorder != 'little': samples.byteswap()
                out.writeframes(samples.tobytes())
        if not count: raise RuntimeError('Neural voice returned no audio.')
        return buf.getvalue(), finish_poses(poses,count) if timing_valid else []

def _recognizer():
    global _model
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError('Install requirements-voice.txt to enable local transcription.') from None
    if _model is None:
        from .recognition import load_recognizer
        _model = load_recognizer(WhisperModel)
    return _model


def warm_recognition():
    # Installed weights only. No audio capture or network access during startup.
    if getattr(sys, 'frozen', False):
        try:
            # Exercise the decoder, speech detector and first inference separately.
            # Silence must never enter a conversation or produce a saved transcript.
            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as silent:
                silent.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
                silent.writeframes(bytes(32000))
            samples = decode_recording(buffer.getvalue())
            with _lock:
                model = _recognizer()
                for vad in (True, False):
                    segments, _ = model.transcribe(samples, vad_filter=vad,
                                                   beam_size=1, max_new_tokens=1, temperature=0.0)
                    next(iter(segments), None)
        except Exception:
            # A real request retries and reports unavailable local recognition.
            return


def transcribe(audio: bytes):
    with _lock:
        samples = decode_recording(audio)
        segments, _ = _recognizer().transcribe(samples, vad_filter=True, beam_size=1)
        parts = []
        total = 0
        for segment in segments:
            text = segment.text.strip()
            total += len(text) + 1
            if total > 12000 or len(parts) >= 1000:
                raise RuntimeError('Transcription exceeded its output limit.')
            if text:
                parts.append(text)
        return ' '.join(parts)


def synthesize_timed(text, rate=165, provider='system', voice='af_heart', mix_voice=None, mix_percent=0, voice_design=None):
    """Return WAV and optional phoneme-derived visual timing from the same audio.

    Native eSpeak worker crashes/timeouts cannot take the server down. Kokoro
    uses model-predicted durations where validated; Windows SAPI uses audio-position
    events for English voices. Missing timing uses RMS.
    """
    validate_selection(provider, voice, mix_voice, mix_percent)
    if provider=='kokoro':
        return _synthesize_neural(text,rate,voice,timing=True)
    if provider=='system' and os.name=='nt':
        from .sapi_timing import synthesize_sapi_timed
        try:
            return synthesize_sapi_timed(text,rate)
        except (OSError,subprocess.SubprocessError,ValueError,wave.Error,EOFError):
            pass  # Preserve the ordinary system voice if timed synthesis is unavailable.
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
    return synthesize(text,rate,provider,voice,mix_voice,mix_percent,voice_design),[]
