import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN

@pytest.fixture
def pull_server(monkeypatch):
    from openpresence import model_setup
    bodies=[]
    messages=[{'status':'pulling manifest'},{'status':'pulling abc','total':100,'completed':45},{'status':'verifying sha256 digest'},{'status':'success'}]
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.path=='/api/pull'
            bodies.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            payload=('\n'.join(map(json.dumps,messages))+'\n').encode()
            self.send_response(200); self.send_header('Content-Length',str(len(payload))); self.end_headers(); self.wfile.write(payload)
        def log_message(self,*args): pass
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=srv.serve_forever,daemon=True); t.start()
    monkeypatch.setattr(model_setup,'PULL_URL',f'http://127.0.0.1:{srv.server_port}/api/pull')
    yield bodies,messages
    srv.shutdown();srv.server_close();t.join()

def test_owner_can_pull_only_curated_local_models(pull_server):
    bodies,_=pull_server
    with TestClient(app) as c:
        assert c.post('/api/models/pull',json={'model':'qwen3:4b','consent':True}).status_code==403
        h={'x-op-token':TOKEN}
        assert c.post('/api/models/pull',headers=h,json={'model':'qwen3:4b'}).status_code==400
        assert c.post('/api/models/pull',headers=h,json={'model':'https://unknown/model','consent':True}).status_code==422
        r=c.post('/api/models/pull',headers=h,json={'model':'qwen3:4b','consent':True})
        events=[json.loads(line) for line in r.text.splitlines()]
        assert r.status_code==200 and events[-1]=={'done':True}
        assert any(e.get('completed')==45 and e.get('total')==100 for e in events)
        assert bodies==[{'model':'qwen3:4b','stream':True}]

def test_truncated_or_failed_pull_is_not_success(pull_server):
    _,messages=pull_server
    messages.pop()
    with TestClient(app) as c:
        r=c.post('/api/models/pull',headers={'x-op-token':TOKEN},json={'model':'nomic-embed-text','consent':True})
        events=[json.loads(line) for line in r.text.splitlines()]
        assert 'error' in events[-1] and not any(e.get('done') for e in events)
    messages.append({'error':'secret provider error'})
    with TestClient(app) as c:
        r=c.post('/api/models/pull',headers={'x-op-token':TOKEN},json={'model':'qwen3:4b','consent':True})
        assert 'secret provider error' not in r.text and '"error"' in r.text

def test_pull_refuses_remote_url(monkeypatch):
    from openpresence import model_setup
    monkeypatch.setattr(model_setup,'PULL_URL','https://example.com/api/pull')
    async def collect():return [e async for e in model_setup.pull_model('qwen3:4b')]
    with pytest.raises(RuntimeError,match='local'):
        asyncio.run(collect())
