import importlib
import json
import subprocess
import sys
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from openpresence.agent_worker import run_once
from openpresence.meetings import MeetingSession
from test_meetings import MockClient

appmod=importlib.import_module('openpresence.app')


@pytest.fixture
def meeting_client(monkeypatch):
    engine=MockClient(); session=MeetingSession(lambda name:engine)
    monkeypatch.setattr(appmod,'meeting',session)
    with TestClient(appmod.app) as client:
        owner={'x-op-token':appmod.TOKEN}
        assert client.post('/api/meetings/join',headers=owner,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if client.get('/api/meetings/status',headers=owner).json()['state']=='connected':break
        def pair(name,worker=False,transcript=False):
            p=client.post('/api/delegation/pair',headers=owner,json={'name':name,'add':True,'allow_local_worker':worker,'share_transcript':transcript}).json()
            h={'x-op-delegate':p['token']}
            path='/api/delegation/pair/'+p['id']+'/assignment'
            task=client.put(path,headers=owner,json={'text':'Review the greeting.'}).json()
            return h,task,path
        yield client,owner,pair,engine


def test_worker_permission_revision_scope_and_review(meeting_client,monkeypatch):
    client,owner,pair,engine=meeting_client
    calls=[]
    async def model(provider,endpoint,model,messages,key):
        calls.append((provider,endpoint,model,messages,key))
        yield 'Private task response.'
    monkeypatch.setattr(appmod,'stream_answer',model)
    denied,task,_=pair('No worker')
    allowed,assignment,_=pair('Local research',worker=True)
    shared,shared_task,_=pair('Shared transcript',worker=True,transcript=True)
    def run(headers,aid,**kwargs):
        return client.post('/api/delegation/run-assignment',headers=headers,json={'assignment_id':aid,**kwargs})
    assert run({},assignment['id']).status_code==403
    assert run(owner,assignment['id']).status_code==403
    assert run(denied,task['id']).status_code==403
    assert run(allowed,task['id']).status_code==409
    assert run(allowed,assignment['id'],include_transcript=True).status_code==403
    assert run(allowed,assignment['id'],model='cloud-model').status_code==422
    assert run(allowed,assignment['id'],endpoint='https://example.com').status_code==422
    assert not calls
    assert run(allowed,assignment['id']).json()['accepted_for_review']
    assert run(allowed,assignment['id']).status_code==409
    assert len(calls)==1 and calls[0][:3]==('ollama','http://127.0.0.1:11434','qwen3:4b') and calls[0][-1] is None
    assert json.loads(calls[0][3][1]['content'])=={'assignment':'Review the greeting.'}
    assert run(shared,shared_task['id'],include_transcript=True,model='qwen3:0.6b').status_code==200
    assert json.loads(calls[-1][3][1]['content'])=={'assignment':'Review the greeting.','recent_transcript':'A: Hello'}
    inbox=client.get('/api/delegation/inbox',headers=owner).json()
    assert inbox['pending_count']==2 and inbox['proposal']['text']=='Private task response.'
    assert client.post('/api/meetings/speak',headers=allowed,json={'text':'Cannot speak'}).status_code==403
    assert not any(n=='speak_text' for n,_ in engine.calls)
    assert client.post('/api/delegation/resolve',headers=owner,json={'id':inbox['proposal']['id']}).status_code==200
    assert run(allowed,assignment['id']).status_code==409


def test_stale_task_and_revocation_discard_inflight_output(meeting_client,monkeypatch):
    client,owner,pair,_=meeting_client
    h,task,path=pair('Revision worker',worker=True)
    async def model(*args):
        appmod.delegation.assign(appmod.meeting,path.split('/')[-2],'New owner task',task['id'])
        yield 'Never submit stale result'
    monkeypatch.setattr(appmod,'stream_answer',model)
    r=client.post('/api/delegation/run-assignment',headers=h,json={'assignment_id':task['id']})
    assert r.status_code==409
    status=client.get('/api/delegation/status',headers=h).json()
    assert status['assignment']['text']=='New owner task' and not status['worker_busy']
    assert client.get('/api/delegation/inbox',headers=owner).json()['proposal'] is None
    async def revoke(*args):
        appmod.delegation.revoke(path.split('/')[-2])
        yield 'Never submit revoked result'
    monkeypatch.setattr(appmod,'stream_answer',revoke)
    assert client.post('/api/delegation/run-assignment',headers=h,json={'assignment_id':status['assignment']['id']}).status_code==403
    assert client.get('/api/delegation/inbox',headers=owner).json()['proposal'] is None


def test_worker_busy_and_bad_output_do_not_create_proposals(meeting_client,monkeypatch):
    from openpresence.model_admission import model_admission
    client,owner,pair,_=meeting_client
    h,task,_=pair('Busy worker',worker=True)
    def run():return client.post('/api/delegation/run-assignment',headers=h,json={'assignment_id':task['id']})
    with model_admission.claim('response'):
        assert run().status_code==409
    assert not client.get('/api/delegation/status',headers=h).json()['worker_busy']
    async def oversized(*args):
        yield 'x'*3001
    monkeypatch.setattr(appmod,'stream_answer',oversized)
    assert run().status_code==503
    assert client.get('/api/delegation/inbox',headers=owner).json()['proposal'] is None
    assert not client.get('/api/delegation/status',headers=h).json()['worker_busy']


def test_actual_cli_process_uses_only_paired_loopback_contract():
    token='fixture-token'; assignment_id='a'*24; calls=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,data):
            payload=json.dumps(data).encode();self.send_response(200);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_GET(self):
            assert self.path=='/api/delegation/status' and self.headers['x-op-delegate']==token
            calls.append(self.path)
            self.reply({'allow_local_worker':True,'share_transcript':False,'may_propose':True,'assignment':{'id':assignment_id,'text':'Private test task','completed':False}})
        def do_POST(self):
            assert self.path=='/api/delegation/run-assignment' and self.headers['x-op-delegate']==token
            calls.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.reply({'accepted_for_review':True,'id':'fixture-reply'})
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        proc=subprocess.run([sys.executable,'-m','openpresence.agent_worker','--port',str(server.server_port),'--model','qwen3:0.6b'],env={**os.environ,'OPENPRESENCE_DELEGATE_TOKEN':token},capture_output=True,text=True,timeout=15)
        assert proc.returncode==0,proc.stderr
        assert 'submitted for owner review' in proc.stdout
        assert token not in proc.stdout and 'Private test task' not in proc.stdout
        assert calls==['/api/delegation/status',{'assignment_id':assignment_id,'model':'qwen3:0.6b','include_transcript':False}]
    finally:
        server.shutdown();server.server_close();worker.join()
