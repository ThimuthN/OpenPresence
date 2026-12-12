from openpresence.app import BOOTSTRAP_TOKEN
import importlib
from fastapi.testclient import TestClient
from openpresence.meetings import MeetingSession
from test_meetings import MockClient

appmod=importlib.import_module('openpresence.app')

def test_explicit_scoped_pairing_and_revocation(monkeypatch):
    engine=MockClient();session=MeetingSession(lambda name:engine)
    monkeypatch.setattr(appmod,'meeting',session)
    with TestClient(appmod.app) as c:
        owner={'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']}
        assert c.post('/api/delegation/pair',headers=owner,json={'share_transcript':True}).status_code==409
        assert c.post('/api/meetings/join',headers=owner,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if c.get('/api/meetings/status',headers=owner).json()['state']=='connected':break
        assert c.post('/api/delegation/pair',json={'share_transcript':True}).status_code==403
        token=c.post('/api/delegation/pair',headers=owner,json={'share_transcript':False}).json()['token']
        ext={'x-op-delegate':token}
        assert c.get('/api/delegation/status',headers=ext).status_code==200
        assert c.get('/api/delegation/transcript',headers=ext).status_code==403
        assert c.post('/api/meetings/speak',headers=ext,json={'text':'Not authorized'}).status_code==403
        assert c.post('/api/delegation/proposal',headers=ext,json={'text':'Draft only'}).status_code==200
        assert c.post('/api/delegation/proposal',headers=ext,json={'text':'Overwrite'}).status_code==409
        proposal=c.get('/api/delegation/inbox',headers=owner).json()['proposal']
        assert proposal['text']=='Draft only'
        assert c.post('/api/delegation/resolve',headers=owner,json={'id':'wrong'}).status_code==409
        assert c.post('/api/delegation/resolve',headers=owner,json={'id':proposal['id']}).status_code==200
        assert c.get('/api/delegation/inbox',headers=owner).json()['proposal'] is None
        new=c.post('/api/delegation/pair',headers=owner,json={'share_transcript':True}).json()['token']
        assert c.get('/api/delegation/status',headers=ext).status_code==403
        ext={'x-op-delegate':new}
        assert c.get('/api/delegation/transcript',headers=ext).json()=={'text':'A: Hello'}
        assert c.post('/api/meetings/leave',headers=owner).status_code==200
        assert c.get('/api/delegation/status',headers=ext).status_code==403
        assert not any(name=='speak_text' for name,_ in engine.calls)

def test_bridge_http_contract():
    import httpx
    from openpresence.delegate_client import DelegateClient
    def handler(request):
        assert request.url.host=='127.0.0.1' and request.headers['x-op-delegate']=='test-token'
        if request.url.path.endswith('/status'):return httpx.Response(200,json={'state':'connected'})
        if request.url.path.endswith('/transcript'):return httpx.Response(403,json={'detail':'Not shared'})
        if request.url.path.endswith('/proposal'):return httpx.Response(200,json={'accepted_for_review':True})
        raise AssertionError(request.url)
    import pytest
    c=DelegateClient('test-token',transport=httpx.MockTransport(handler))
    try:
        assert c.status()['state']=='connected'
        with pytest.raises(RuntimeError,match='Not shared'):c.transcript()
        assert c.propose('draft')['accepted_for_review']
    finally:c.close()


def test_pairing_expiration_and_session_binding():
    from types import SimpleNamespace
    import pytest
    from openpresence.delegation import Delegation
    clock=[0];d=Delegation(ttl=30,clock=lambda:clock[0]);task=SimpleNamespace(done=lambda:False);meeting=SimpleNamespace(state='connected',task=task)
    token=d.pair(meeting,True)['token'];clock[0]=31
    with pytest.raises(PermissionError):d.authorize(meeting,token)
    token=d.pair(meeting,True)['token'];meeting.task=SimpleNamespace(done=lambda:False)
    with pytest.raises(PermissionError):d.authorize(meeting,token)

def test_unpaired_local_client_cannot_bootstrap_owner_token():
    with TestClient(appmod.app) as c:
        assert c.get('/api/session').status_code==403
        assert c.get('/api/session',headers={'x-op-bootstrap':'wrong'}).status_code==403
        assert c.get('/health').json()=={'status':'ready'}
