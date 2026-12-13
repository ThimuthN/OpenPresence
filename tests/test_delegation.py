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

def test_multiple_named_pairings_keep_permissions_and_revoke_independently():
    from types import SimpleNamespace
    from openpresence.delegation import Delegation
    import pytest
    meeting=SimpleNamespace(state='connected',task=SimpleNamespace(done=lambda:False))
    d=Delegation();a=d.pair(meeting,True,'Research',add=True);b=d.pair(meeting,False,'Engineering',add=True)
    assert d.authorize(meeting,a['token']).share_transcript
    assert not d.authorize(meeting,b['token']).share_transcript
    d.propose(meeting,a['token'],'First');d.propose(meeting,b['token'],'Second')
    inbox=d.inbox(meeting)
    assert len(inbox['agents'])==2 and inbox['pending_count']==2 and inbox['proposal']['agent_name']=='Research'
    d.resolve(meeting,inbox['proposal']['id']);assert d.inbox(meeting)['proposal']['text']=='Second'
    d.revoke(a['id']);assert d.inbox(meeting)['pending_count']==1
    with pytest.raises(PermissionError):d.authorize(meeting,a['token'])
    assert d.authorize(meeting,b['token']).name=='Engineering'
    d.revoke();assert not d.inbox(meeting)['paired']


def test_pairing_capacity_and_unique_labels():
    from types import SimpleNamespace
    from openpresence.delegation import Delegation
    import pytest
    m=SimpleNamespace(state='connected',task=SimpleNamespace(done=lambda:False));d=Delegation()
    d.pair(m,False,'A',add=True)
    with pytest.raises(ValueError,match='name'):d.pair(m,False,'a',add=True)
    for n in 'BCD':d.pair(m,False,n,add=True)
    with pytest.raises(ValueError,match='4'):d.pair(m,False,'E',add=True)


def test_assigned_task_revision_completion_and_isolation(monkeypatch):
    session=MeetingSession(lambda name:MockClient())
    monkeypatch.setattr(appmod,'meeting',session)
    with TestClient(appmod.app) as c:
        owner={'x-op-token':appmod.TOKEN}
        assert c.post('/api/meetings/join',headers=owner,json={'url':'https://meet.google.com/abc-defg-hij','consent':True}).status_code==200
        for _ in range(100):
            if c.get('/api/meetings/status',headers=owner).json()['state']=='connected':break
        a=c.post('/api/delegation/pair',headers=owner,json={'name':'Research','add':True}).json()
        b=c.post('/api/delegation/pair',headers=owner,json={'name':'Engineering','add':True}).json()
        ha={'x-op-delegate':a['token']};hb={'x-op-delegate':b['token']}
        path='/api/delegation/pair/'+a['id']+'/assignment'
        assert c.put(path,headers=ha,json={'text':'Unauthorized'}).status_code==403
        first=c.put(path,headers=owner,json={'text':'Check the evidence.'}).json()
        assert c.get('/api/delegation/status',headers=ha).json()['assignment']==first
        assert c.get('/api/delegation/status',headers=hb).json()['assignment'] is None
        assert c.get('/api/delegation/transcript',headers=ha).status_code==403
        assert c.put(path,headers=owner,json={'text':'Stale editor'}).status_code==409
        second=c.put(path,headers=owner,json={'text':'Review decision only.','expected_id':first['id']}).json()
        def propose(headers,aid):
            return c.post('/api/delegation/proposal',headers=headers,json={'text':'Answer','assignment_id':aid})
        assert propose(ha,first['id']).status_code==409
        assert propose(hb,second['id']).status_code==409
        assert c.post('/api/delegation/proposal',headers=ha,json={'text':'Missing revision'}).status_code==409
        assert propose(ha,second['id']).status_code==200
        assert c.put(path,headers=owner,json={'text':'Do not discard','expected_id':second['id']}).status_code==409
        inbox=c.get('/api/delegation/inbox',headers=owner).json()
        assert inbox['proposal']['assignment']==second
        assert c.post('/api/delegation/resolve',headers=owner,json={'id':inbox['proposal']['id']}).status_code==200
        status=c.get('/api/delegation/status',headers=ha).json()
        assert status['assignment']['completed'] and not status['may_propose']
        assert propose(ha,second['id']).status_code==409
        assert c.post('/api/meetings/leave',headers=owner).status_code==200
        assert c.get('/api/delegation/status',headers=ha).status_code==403
