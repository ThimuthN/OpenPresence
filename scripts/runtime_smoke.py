"""Opt-in real local CPU/model smoke test, independent of deterministic fixtures.

Requires a running local Ollama with qwen3:0.6b installed and a system voice.
Uses a temporary library, fixed synthetic prompts and no credentials.
Run from the repository root: python -m scripts.runtime_smoke
"""
import io
import json
import os
import re
import tempfile
import wave
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

MODEL = 'qwen3:0.6b'
ENDPOINT = 'http://127.0.0.1:11434'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_runtime():
    with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
        version = client.get(ENDPOINT+'/api/version')
        version.raise_for_status()
        inventory = client.get(ENDPOINT+'/api/tags')
        inventory.raise_for_status()
        entries = inventory.json()['models']
        entry = next((x for x in entries if x.get('name') == MODEL), None)
        require(entry is not None, 'Install the smoke-test model first: ollama pull '+MODEL)
        digest = entry.get('digest', '')
        require(re.fullmatch(r'(?:sha256:)?[a-fA-F0-9]{64}', digest), 'No model digest returned.')
        return {'ollama_version': version.json()['version'], 'model': MODEL, 'digest': digest}


def run():
    result = check_runtime()
    # Never reuse a person's library or permit external inference for a smoke test.
    with tempfile.TemporaryDirectory(prefix='openpresence-smoke-') as tmp:
        os.environ['OPENPRESENCE_DB'] = str(Path(tmp)/'smoke.sqlite3')
        os.environ.pop('OPENPRESENCE_ALLOW_REMOTE', None)
        from openpresence.app import app, TOKEN
        headers = {'x-op-token': TOKEN}
        config = {'provider': 'ollama', 'endpoint': ENDPOINT, 'model': MODEL}
        with TestClient(app) as client:
            diagnostic = client.get('/api/diagnostics', headers=headers)
            require(diagnostic.status_code == 200, 'System check failed.')
            require(MODEL in diagnostic.json()['models'], 'System check missed the installed model.')
            benchmark = client.post('/api/models/benchmark', headers=headers,
                                    json={**config, 'consent': True})
            require(benchmark.status_code == 200, 'Real benchmark failed: '+benchmark.text[:300])
            metrics = benchmark.json()
            require(metrics['characters'] > 0 and metrics['chunks'] > 0 and
                    0 <= metrics['first_text_ms'] <= metrics['total_ms'], 'Invalid model measurements.')
            result['benchmark'] = metrics
            reply = client.post('/api/chat', headers=headers, json={**config, 'messages':[
                {'role':'user','content':'Say hello in one short sentence.'}]})
            require(reply.status_code == 200, 'Real chat failed.')
            events = [json.loads(line) for line in reply.text.splitlines() if line.strip()]
            require(bool(events) and events[-1].get('done') is True and not any('error' in x for x in events),
                    'Model stream failed to complete.')
            answer = ''.join(x.get('delta','') for x in events).strip()
            require(bool(answer), 'Model returned an empty answer.')
            result['chat_characters'] = len(answer)
            speech = client.post('/api/speech', headers=headers, json={'text':answer[:240], 'timing':True})
            require(speech.status_code == 200, 'System voice failed.')
            with wave.open(io.BytesIO(speech.content)) as wav:
                require(wav.getnframes() > 0 and wav.getframerate() > 0, 'No audio produced.')
                result['speech_seconds'] = round(wav.getnframes()/wav.getframerate(), 3)
                result['speech_sample_rate'] = wav.getframerate()
            result['timed_visemes'] = len(json.loads(speech.headers.get('x-op-visemes','[]')))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    run()
