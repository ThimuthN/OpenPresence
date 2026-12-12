import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from openpresence import library
from openpresence.app import app, TOKEN

@pytest.fixture
def workspace(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB',str(tmp_path/'test.sqlite'))
    a=library.save_agent(None,{'name':'Other','personality':'','avatar':'nova','accent':'#abcdef'})['id']
    library.add_document('default','Maintenance','The automobile requires lubrication every spring.')
    library.add_document('default','Lunch','A sandwich with cheese.')
    library.add_document(a,'Private','PRIVATE: vehicle service is tomorrow.')
    return a

@pytest.fixture
def embed_server(monkeypatch):
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert self.path=='/api/embed' and d['model']=='nomic-embed-text' and d['truncate'] is False
            calls.extend(d['input'])
            vectors=[[1,0] if any(x in s.lower() for x in ('vehicle','automobile')) else [0,1] for s in d['input']]
            payload=json.dumps({'embeddings':vectors}).encode()
            self.send_response(200);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def log_message(self,*args): pass
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
    monkeypatch.setattr('openpresence.semantic.EMBED_URL',f'http://127.0.0.1:{srv.server_port}/api/embed')
    yield calls
    srv.shutdown();srv.server_close();t.join()

def test_semantic_synonyms_and_scope(workspace,embed_server):
    from openpresence.semantic import retrieve_semantic
    assert library.retrieve('default','vehicle service')==[]
    hits=asyncio.run(retrieve_semantic('default','vehicle service'))
    assert [h['title'] for h in hits]==['Maintenance']
    assert not any('PRIVATE' in s for s in embed_server)

def test_semantic_chat_contract(workspace,embed_server,monkeypatch):
    async def fake(*args):
        assert 'lubrication' in args[3][0]['content']
        yield 'Every spring.'
    monkeypatch.setattr('openpresence.app.stream_answer',fake)
    with TestClient(app) as c:
        r=c.post('/api/chat',headers={'x-op-token':TOKEN},json={'use_knowledge':True,'knowledge_mode':'semantic','messages':[{'role':'user','content':'vehicle service'}]})
    assert r.status_code==200 and json.loads(r.text.splitlines()[0])['sources'][0]['title']=='Maintenance'

def test_semantic_limits_and_bad_vectors(workspace,monkeypatch):
    from openpresence import semantic
    monkeypatch.setattr(semantic,'MAX_PASSAGES',1)
    with pytest.raises(ValueError,match='too large'):
        asyncio.run(semantic.retrieve_semantic('default','question'))
    for rows in ([[float('nan'),1]],[[0,0]],[[1,2],[1]],[[True,1]]):
        with pytest.raises(RuntimeError): semantic.normalize_vectors(rows,len(rows))

def test_semantic_no_cloud_fallback(workspace,monkeypatch):
    from openpresence import semantic
    monkeypatch.setattr(semantic,'EMBED_URL','https://example.org/api/embed')
    with pytest.raises(RuntimeError,match='local'):
        asyncio.run(semantic.retrieve_semantic('default','vehicle'))
