from openpresence.app import BOOTSTRAP_TOKEN
import asyncio
import importlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest
from fastapi.testclient import TestClient
from openpresence.providers import stream_answer
from openpresence.meetings import MeetingSession
from test_meetings import MockClient

appmod=importlib.import_module('openpresence.app')

def test_stream_output_budget():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers['Content-Length']))
            payload=(json.dumps({'message':{'content':'x'*30000},'done':True})+'\n').encode()
            self.send_response(200); self.send_header('Content-Length',str(len(payload))); self.end_headers(); self.wfile.write(payload)
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=server.serve_forever,daemon=True); t.start()
    async def run():
        with pytest.raises(RuntimeError,match='output limit'):
            async for _ in stream_answer('ollama',f'http://127.0.0.1:{server.server_port}','test',[]): pass
    try: asyncio.run(run())
    finally: server.shutdown(); server.server_close(); t.join()

def test_draft_invalidated_when_meeting_ends(monkeypatch):
    session=MeetingSession(lambda name:MockClient())
    monkeypatch.setattr(appmod,'meeting',session)
    async def stream(*args):
        yield 'Private draft'
        await session.stop()
    monkeypatch.setattr(appmod,'stream_answer',stream)
    with TestClient(appmod.app) as c:
        headers={'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']}
        assert c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if c.get('/api/meetings/status',headers=headers).json()['state']=='connected': break
        r=c.post('/api/meetings/draft',headers=headers,json={'question':'Q','messages':[{'role':'user','content':'Q'}]})
        assert r.status_code==409
        assert 'ended' in r.json()['detail'].lower()


def test_local_assist_baselines_and_drafts_only_new_addressed_question(monkeypatch):
    from types import SimpleNamespace
    class TranscriptClient(MockClient):
        text='Nova, old question?'
        async def read_resource(self,name):
            return [SimpleNamespace(text=json.dumps({'segments':[{'speaker':'Alex','text':self.text}]}))]
    engine=TranscriptClient();session=MeetingSession(lambda name:engine)
    monkeypatch.setattr(appmod,'meeting',session)
    calls=[]
    async def stream(*args):
        calls.append(args)
        yield 'A reviewable answer.'
    monkeypatch.setattr(appmod,'stream_answer',stream)
    with TestClient(appmod.app) as c:
        headers={'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']}
        assert c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if c.get('/api/meetings/status',headers=headers).json()['state']=='connected': break
        def assist(**body):return c.post('/api/meetings/assist',headers=headers,json=body)
        assert assist(endpoint='https://example.org/v1').status_code==409
        baseline=assist().json();assert baseline['text'] is None and not calls
        engine.text='Hey Nova, what is the deadline?'
        answer=assist(cursor=baseline['cursor']).json()
        assert answer['text']=='A reviewable answer.' and len(calls)==1
        assert answer['question']=='what is the deadline?'
        assert assist(cursor=answer['cursor']).json()['text'] is None
        assert not any(name=='speak_text' for name,_ in engine.calls)

def test_draft_cannot_cross_meeting_change_during_retrieval(monkeypatch):
    session=MeetingSession(lambda name:MockClient());monkeypatch.setattr(appmod,'meeting',session)
    async def retrieve(*args):
        await session.stop()
        await session.start('https://meet.google.com/xyz-abcd-efg','Nova',True)
        for _ in range(100):
            if session.state=='connected':break
            await asyncio.sleep(.005)
        return []
    async def model(*args):
        yield 'Should never be drafted in the new meeting.'
    monkeypatch.setattr(appmod,'retrieve_knowledge',retrieve)
    monkeypatch.setattr(appmod,'stream_answer',model)
    with TestClient(appmod.app) as c:
        headers={'x-op-token':appmod.TOKEN}
        assert c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if c.get('/api/meetings/status',headers=headers).json()['state']=='connected':break
        r=c.post('/api/meetings/draft',headers=headers,json={'question':'Q','use_knowledge':True,'messages':[{'role':'user','content':'Q'}]})
        assert r.status_code==409 and 'changed' in r.json()['detail'].lower()
