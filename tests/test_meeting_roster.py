"""Participant presence is engine-reported, not authenticated identity."""
import asyncio
import json
import importlib
from types import SimpleNamespace as NS
from fastapi.testclient import TestClient
from openpresence.meetings import MeetingSession, participant_names
from test_meetings import MockClient
from test_meeting_contract import wait_connected
import pytest

appmod=importlib.import_module('openpresence.app')

@pytest.mark.parametrize('result',[
    NS(structured_content={'result':[{'name':'Alex','email':'private@example.com'},{'name':'Nova (AI)'},{'name':'Lee\nGuest'}]},content=[]),
    NS(content=[NS(text=json.dumps([{'name':'Alex','email':'private@example.com'},{'name':'Nova (AI)'},{'name':'Lee\nGuest'}]))]),
])
def test_roster_returns_names_only(result):
    assert participant_names(result)==['Alex','Nova (AI)','Lee Guest']


def test_roster_invalid_response_not_empty_success():
    with pytest.raises(ValueError):participant_names(NS(content=[NS(text='Not a roster')]))


def test_owner_roster_route(monkeypatch):
    class RosterClient(MockClient):
        async def call_tool(self,name,args):
            if name=='get_participants':
                self.calls.append((name,args))
                return NS(is_error=False,content=[NS(text='[{"name":"Alex","email":"private@example.com"}]')])
            return await super().call_tool(name,args)
    engine=RosterClient();session=MeetingSession(lambda name:engine);monkeypatch.setattr(appmod,'meeting',session)
    with TestClient(appmod.app) as c:
        headers={'x-op-token':appmod.TOKEN}
        assert c.get('/api/meetings/participants',headers=headers).status_code==409
        assert c.get('/api/meetings/participants').status_code==403
        c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':True})
        for _ in range(100):
            if c.get('/api/meetings/status',headers=headers).json()['state']=='connected':break
        r=c.get('/api/meetings/participants',headers=headers)
        assert r.status_code==200 and r.json()=={'names':['Alex']}
        assert 'private@example.com' not in r.text
        assert ('get_participants',{}) in engine.calls
        c.post('/api/meetings/leave',headers=headers)
        assert c.get('/api/meetings/participants',headers=headers).status_code==409
