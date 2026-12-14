from openpresence.app import BOOTSTRAP_TOKEN
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient
from openpresence.meetings import MeetingSession, meeting_provider
from openpresence.app import app

@pytest.mark.parametrize('url,expected',[
('https://meet.google.com/abc-defg-hij','Google Meet'),
('https://us02web.zoom.us/j/123456789?pwd=abc','Zoom'),
('https://teams.microsoft.com/l/meetup-join/abc','Microsoft Teams')])
def test_providers(url,expected): assert meeting_provider(url)==expected

@pytest.mark.parametrize('url',['http://meet.google.com/abc-defg-hij','https://meet.google.com.evil.net/abc-defg-hij','https://evil.net/?x=https://zoom.us/j/123','https://user@zoom.us/j/123','https://zoom.us:8000/j/123','https://teams.microsoft.com/other','https://meet.google.com/abc','https://zoom.us/j/123\\evil',
    'https://@zoom.us/j/123', '\x00https://meet.google.com/abc-defg-hij'])
def test_rejects(url):
    with pytest.raises(ValueError): meeting_provider(url)


@pytest.mark.parametrize('url,provider', [
    ('https://teams.live.com/meet/1234567890123?p=abc', 'Microsoft Teams'),
    ('https://teams.microsoft.com/l/meetup-join/19%3ameeting_Yj%40thread.v2/0?context=%7B%7D', 'Microsoft Teams'),
    ('https://us04web.zoom.us/wc/123456789/join?pwd=abc', 'Zoom'),
    ('https://zoom.us/wc/join/123456789?pwd=abc', 'Zoom'),
    ('https://zoom.us/my/meeting.room', 'Zoom'),
    ('https://meet.google.com/abc-defg-hij?authuser=0', 'Google Meet'),
])
def test_current_invitations(url, provider):
    assert meeting_provider(url) == meeting_provider(url, browser_only=True) == provider


@pytest.mark.parametrize('url,provider', [
    ('https://teams.cloud.microsoft/meet/123?p=test', 'Microsoft Teams'),
    ('https://us02web.zoom.com/j/123?pwd=abc', 'Zoom'),
])
def test_browser_links_unsupported_by_joinly(url, provider):
    assert meeting_provider(url, browser_only=True) == provider
    with pytest.raises(ValueError, match='presenter'):
        meeting_provider(url)


@pytest.mark.parametrize('url', [
    'https://meet.google.com/abc-defg-hij',
    'https://teams.microsoft.com/meet/1234567890?p=fixture',
])
def test_separate_passcodes_never_sent_to_providers_that_ignore_them(url):
    async def run():
        engine = MockClient()
        session = MeetingSession(lambda _: engine)
        with pytest.raises(ValueError, match='Zoom'):
            await session.start(url, 'Nova', True, 'private-code')
        assert session.task is None and not engine.calls
    asyncio.run(run())


@pytest.mark.parametrize('url', [
    'https://zoom.us/j/123/../../other', 'https://zoom.us/my/..', 'https://example.com.zoom.us/j/123',
    'https://teams.microsoft.com/meet/', 'https://teams.microsoft.com/meet/not-a-code',
    'https://teams.microsoft.com/l/meetup-join/%2e%2e/0', 'https://teams.microsoft.com/l/meetup-join/a%2Fb',
    'https://teams.cloud.microsoft.invalid/meet/123', 'https://meet.google.com/abc-defg-hij#fragment',
    'https://us02web.zoom.com/j/123/extra', 'https://zoom.us:/j/123', 'https://zoom.us/j/１２３',
])
def test_unexpected_paths_and_origins_are_never_opened(url):
    for browser_only in (False, True):
        with pytest.raises(ValueError):
            meeting_provider(url, browser_only=browser_only)

class MockClient:
    def __init__(self,fail=False): self.calls=[];self.fail=fail
    async def __aenter__(self): return self
    async def __aexit__(self,*args): pass
    async def call_tool(self,name,args):
        self.calls.append((name,args))
        if name=='get_participants':
            bot = next(args['participant_name'] for tool, args in reversed(self.calls) if tool=='join_meeting')
            return SimpleNamespace(structured_content={'result':[{'name':'Alex'}, {'name':bot,'infos':['You']}]})
        return SimpleNamespace(is_error=self.fail and name=='join_meeting')
    async def read_resource(self,name): return [SimpleNamespace(text=json.dumps({'segments':[{'speaker':'A','text':'Hello'}]}))]

@pytest.mark.parametrize('url', [
    'https://meet.google.com/abc-defg-hij',
    'https://teams.microsoft.com/l/meetup-join/19%3ameeting_X%40thread.v2/0',
    'https://us02web.zoom.us/j/123456789',
])
def test_lifecycle(url):
    async def run():
        client=MockClient(); names=[]
        def factory(name): names.append(name);return client
        session=MeetingSession(factory)
        with pytest.raises(ValueError):await session.start(url,'Nova',False)
        assert not client.calls
        await session.start(url,'Nova',True)
        for _ in range(50):
            if session.state=='connected':break
            await asyncio.sleep(.01)
        assert session.state=='connected';assert names==['Nova (AI)']
        with pytest.raises(ValueError): await session.start(url,'Nova',True)
        assert await session.command('transcript')=='A: Hello'
        assert await session.command('speak','Approved')=={'submitted':True}
        await session.stop();assert session.state=='idle';assert client.calls[-1][0]=='leave_meeting'
    asyncio.run(run())

def test_rejected_join():
    async def run():
        s=MeetingSession(lambda name:MockClient(fail=True));await s.start('https://meet.google.com/abc-defg-hij','Nova',True);await s.task;assert s.state=='error';await s.stop()
    asyncio.run(run())


@pytest.mark.parametrize('name,consent', [('Nova\x00Guest', True), ('Nova\u202e', True),
                                           ('Nova', 'false'), ('Nova', 1)])
def test_ambiguous_ai_label_or_consent_never_starts_engine(name, consent):
    async def run():
        client = MockClient()
        session = MeetingSession(lambda _: client)
        with pytest.raises(ValueError):
            await session.start('https://zoom.us/j/123', name, consent)
        assert session.task is None and not client.calls
    asyncio.run(run())

def test_http_requires_approval(monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_ALLOW_REMOTE','1')
    with TestClient(app) as c:
        token=c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token'];headers={'x-op-token':token}
        assert c.post('/api/meetings/join',json={}).status_code==403
        assert c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':False}).status_code==400
        assert c.post('/api/meetings/join',headers=headers,json={'url':'https://meet.google.com/abc-defg-hij','consent':'false'}).status_code==422
        r=c.post('/api/meetings/draft',headers=headers,json={'endpoint':'https://example.org/v1','question':'Q','messages':[{'role':'user','content':'Q'}]});assert r.status_code==409 and 'Explicit approval' in r.json()['detail']
