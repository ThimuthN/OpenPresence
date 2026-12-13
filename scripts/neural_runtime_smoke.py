"""Opt-in, synthetic CPU neural TTS -> local STT integration verification.

Run from a clean venv with requirements-voice.txt and requirements-neural-voice.txt
installed. First use downloads the upstream voice and recognition model files.
No microphone, account credentials or personal data is used.
"""
import difflib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time
import wave

from fastapi.testclient import TestClient

PHRASE = 'The weather today is sunny. Open the window and enjoy the fresh air.'


def words(text):
    return re.findall(r'[a-z]+', text.lower())


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run():
    os.environ['OPENPRESENCE_STT_MODEL'] = 'tiny.en'
    os.environ.pop('OPENPRESENCE_ALLOW_REMOTE', None)
    result = {'stt_model':'tiny.en','tts_voice':'af_heart','device':'cpu',
              'packages':{name:importlib.metadata.version(name) for name in
                          ('kokoro','faster-whisper','av','torch','ctranslate2','misaki','transformers')}}
    with tempfile.TemporaryDirectory(prefix='op-neural-smoke-') as folder:
        os.environ['OPENPRESENCE_DB'] = str(Path(folder)/'smoke.sqlite3')
        from openpresence.app import app, TOKEN
        headers = {'x-op-token':TOKEN}
        with TestClient(app) as client:
            runs=[]
            for i in range(3):
                start=time.perf_counter()
                response=client.post('/api/speech',headers=headers,json={'text':PHRASE,'voice_provider':'kokoro','voice':'af_heart','timing':True})
                elapsed=time.perf_counter()-start
                require(response.status_code==200, 'Neural speech API failed: '+response.text[:200] if response.status_code!=200 else '')
                with wave.open(io.BytesIO(response.content)) as audio:
                    seconds=audio.getnframes()/audio.getframerate()
                    require(audio.getframerate()==24000 and 0<seconds<30, 'Invalid neural waveform.')
                poses=json.loads(response.headers.get('x-op-visemes','[]'))
                require(len(poses)>5 and poses[-1][0]<=seconds*1000 and len({p[1] for p in poses})>=3, 'Missing or invalid predicted neural visemes.')
                start=time.perf_counter()
                transcript=client.post('/api/transcribe',headers=headers,files={'audio':('synthetic.wav',response.content,'audio/wav')})
                recognition=time.perf_counter()-start
                require(transcript.status_code==200, 'Local STT API failed: '+transcript.text[:200])
                text=transcript.json()['text']
                similarity=difflib.SequenceMatcher(a=words(PHRASE),b=words(text),autojunk=False).ratio()
                require(similarity>=0.75, 'Synthetic round trip failed text match: '+text)
                runs.append({'iteration':i+1,'tts_seconds':round(elapsed,3),'audio_seconds':round(seconds,3),'stt_seconds':round(recognition,3),'tts_real_time_factor':round(elapsed/seconds,3),'stt_real_time_factor':round(recognition/seconds,3),'word_similarity':round(similarity,3),'transcript':text,'viseme_events':len(poses)})
            result['runs']=runs
            result['cold_run_includes_model_loading_or_download']=True
            # Actual native decoder duration gate, before a second model invocation.
            buf=io.BytesIO()
            with wave.open(buf,'wb') as wav:
                wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
                wav.writeframes(b'\0\0'*(16000*66))
            reject=client.post('/api/transcribe',headers=headers,files={'audio':('too-long.wav',buf.getvalue(),'audio/wav')})
            require(reject.status_code==413, 'Decoded audio duration limit did not reject.')
            result['duration_limit_verified']=True
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    run()
