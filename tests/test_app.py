from openpresence.app import BOOTSTRAP_TOKEN
import asyncio
import json
import struct
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app
from openpresence.providers import validate_endpoint, stream_answer
from openpresence.voice import synthesize, voice_available

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture
def upstream():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert data['stream'] is True
            assert data['messages'][-1]['content']=='Hello'
            if self.path=='/api/chat':
                payload=b'{"message":{"content":"Hello "}}\n{"message":{"content":"there"},"done":true}\n'
            elif self.path=='/v1/chat/completions':
                payload=b'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\ndata: {"choices":[{"delta":{"content":"there"}}]}\n\ndata: [DONE]\n\n'
            else:
                self.send_error(404);return
            self.send_response(200);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    yield f'http://127.0.0.1:{server.server_port}'
    server.shutdown();server.server_close();t.join()

def auth(c): return {'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']}

def test_index(client):
    r=client.get('/');assert r.status_code==200 and 'OpenPresence' in r.text
    assert 'frame-ancestors' in r.headers['Content-Security-Policy']

def test_requires_token(client): assert client.post('/api/chat',json={}).status_code==403

def test_host_and_origin(client):
    assert client.get('/api/session',headers={'host':'evil.test'}).status_code==403
    assert client.get('/api/session',headers={'origin':'https://evil.test'}).status_code==403

@pytest.mark.parametrize('url',['https://example.org','file:///tmp/a','http://user:pass@localhost','http://localhost?x=y'])
def test_endpoint_denial(url,monkeypatch):
    monkeypatch.delenv('OPENPRESENCE_ALLOW_REMOTE',raising=False)
    with pytest.raises(ValueError):validate_endpoint(url)

def test_remote_opt_in(monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_ALLOW_REMOTE','1')
    assert validate_endpoint('https://example.org/v1/')=='https://example.org/v1'
    with pytest.raises(ValueError):validate_endpoint('http://example.org')

@pytest.mark.parametrize('provider,suffix',[('ollama',''),('compatible','/v1')])
def test_chat_http_stream(client,upstream,provider,suffix):
    r=client.post('/api/chat',headers=auth(client),json={'provider':provider,'endpoint':upstream+suffix,'model':'test-model','messages':[{'role':'user','content':'Hello'}]})
    events=[json.loads(l) for l in r.text.splitlines()];assert events==[{'delta':'Hello '},{'delta':'there'},{'done':True}]

def test_reject_remote_request(client,monkeypatch):
    monkeypatch.delenv('OPENPRESENCE_ALLOW_REMOTE',raising=False)
    r=client.post('/api/chat',headers=auth(client),json={'endpoint':'https://example.org','messages':[{'role':'user','content':'Hello'}]})
    assert r.status_code==400

@pytest.mark.skipif(not voice_available(),reason='No OS speech engine')
def test_real_speech(client):
    r=client.post('/api/speech',headers=auth(client),json={'text':'Hello, OpenPresence.'})
    assert r.status_code==200 and r.content[:4]==b'RIFF' and r.content[8:12]==b'WAVE' and len(r.content)>1000

def test_empty_recording(client):
    assert client.post('/api/transcribe',headers=auth(client),files={'audio':('empty',b'')}).status_code==413

def test_diagnostics(client):
    assert client.get('/api/diagnostics').status_code==403
    r=client.get('/api/diagnostics',headers=auth(client));assert r.status_code==200
    d=r.json();assert isinstance(d['gpus'],list) and isinstance(d['ollama_running'],bool) and d['recommended_model']

@pytest.mark.skipif(not voice_available(),reason='No OS speech engine')
def test_timed_speech_returns_matching_audio(client):
    import io,wave,os
    from ctypes.util import find_library
    r=client.post('/api/speech',headers=auth(client),json={'text':'Mom, we see you. Hello from OpenPresence.','timing':True})
    assert r.status_code==200
    with wave.open(io.BytesIO(r.content)) as wav:
        duration=wav.getnframes()/wav.getframerate()*1000
    if 'x-op-visemes' in r.headers or (os.name!='nt' and (find_library('espeak-ng') or find_library('espeak'))):
        timeline=json.loads(r.headers['x-op-visemes'])
        assert len(timeline)>5
        assert {shape for _,shape in timeline}>={'closed','round','wide'}
        assert [ms for ms,_ in timeline]==sorted(ms for ms,_ in timeline)
        assert 0<=timeline[0][0]<timeline[-1][0]<=duration
        assert duration-timeline[-1][0]<2
    else:
        assert 'x-op-visemes' not in r.headers
