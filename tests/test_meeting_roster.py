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


class ChangingRoster(MockClient):
    def __init__(self):
        super().__init__()
        self.names = ['Alex', 'Nova (AI)']
        self.reads = 0

    async def call_tool(self, name, args):
        if name == 'get_participants':
            self.calls.append((name, args))
            return NS(structured_content={'result': [{'name': n} for n in self.names]})
        return await super().call_tool(name, args)

    async def read_resource(self, name):
        self.reads += 1
        self.names.append('Late arrival')
        return await super().read_resource(name)


async def joined(engine):
    session = MeetingSession(lambda name: engine)
    await session.start('https://zoom.us/j/123', 'Nova', True)
    await wait_connected(session)
    return session


@pytest.mark.parametrize('action', ['speak', 'chat', 'transcript', 'unmute', 'participants'])
def test_roster_change_stops_commands_and_leaves(action):
    async def run():
        engine = ChangingRoster()
        session = await joined(engine)
        engine.names.reverse()
        assert await session.command('participants') == engine.names
        engine.names.append('Alex')  # A second attendee with the same display name.
        with pytest.raises(RuntimeError, match='consent'):
            await session.command(action, 'Previously approved')
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and 'Alex' not in session.error
        assert engine.reads == 0
        assert [name for name, _ in engine.calls if name != 'get_participants'] == ['join_meeting', 'leave_meeting']
        with pytest.raises(ValueError, match='consent'):
            await session.start('https://zoom.us/j/123', 'Nova', False)
    asyncio.run(run())


def test_transcript_withheld_on_midread_arrival():
    async def run():
        engine = ChangingRoster()
        session = await joined(engine)
        with pytest.raises(RuntimeError, match='consent'):
            await session.command('transcript')
        await asyncio.wait_for(session.task, 1)
        assert engine.reads == 1 and engine.calls[-1][0] == 'leave_meeting'
    asyncio.run(run())


def test_idle_departure_triggers_leave_without_reading_transcript(monkeypatch):
    monkeypatch.setattr('openpresence.meetings.ROSTER_INTERVAL', .025)

    async def run():
        engine = ChangingRoster()
        session = await joined(engine)
        engine.names.remove('Alex')
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and 'consent' in session.error
        assert engine.reads == 0 and engine.calls[-1][0] == 'leave_meeting'
    asyncio.run(run())


@pytest.mark.parametrize('mutation', ['joined', 'unavailable', 'unchanged'])
def test_long_speech_keeps_checking_participants_and_cancels_on_change(monkeypatch, mutation):
    monkeypatch.setattr('openpresence.meetings.ROSTER_INTERVAL', .02)

    class LongSpeech(ChangingRoster):
        def __init__(self):
            super().__init__()
            self.speaking = asyncio.Event()
            self.recheck = asyncio.Event()
            self.stopped = asyncio.Event()

        async def call_tool(self, name, args):
            if name == 'speak_text':
                self.calls.append((name, args))
                self.speaking.set()
                try:
                    await self.recheck.wait()
                    if mutation == 'unchanged':
                        return NS(is_error=False, content=[NS(text='Finished speaking.')])
                    await asyncio.Event().wait()
                finally:
                    self.stopped.set()
            if name == 'get_participants' and self.speaking.is_set():
                self.recheck.set()
                if mutation == 'joined':
                    self.names.append('New participant')
                if mutation == 'unavailable':
                    return NS(is_error=True)
            if name == 'leave_meeting':
                assert self.stopped.is_set()
            return await super().call_tool(name, args)

    async def run():
        engine = LongSpeech()
        session = await joined(engine)
        active = asyncio.create_task(session.command('speak', 'Reviewed answer'))
        try:
            await asyncio.wait_for(engine.speaking.wait(), 1)
            await asyncio.wait_for(engine.recheck.wait(), .5)
            if mutation == 'unchanged':
                assert await asyncio.wait_for(active, 1) == {'submitted': True}
                assert session.state == 'connected'
            else:
                with pytest.raises(RuntimeError, match='participant list'):
                    await asyncio.wait_for(active, 1)
                await asyncio.wait_for(session.task, 1)
                assert session.state == 'error' and not session.leave_unconfirmed
        finally:
            await session.stop()
            await asyncio.gather(active, return_exceptions=True)
        assert [name for name, _ in engine.calls if name != 'get_participants'] == [
            'join_meeting', 'speak_text', 'leave_meeting']
    asyncio.run(run())


@pytest.mark.parametrize('names', [[' '], ['x' * 121], ['Alex'] * 201, [None]])
def test_unverifiable_initial_roster_never_connects(names):
    async def run():
        engine = ChangingRoster()
        engine.names = names
        session = MeetingSession(lambda name: engine)
        await session.start('https://zoom.us/j/123', 'Nova', True)
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and 'participant' in session.error
        assert [name for name, _ in engine.calls] == ['join_meeting', 'get_participants', 'leave_meeting']
    asyncio.run(run())


def test_owner_roster_route(monkeypatch):
    class RosterClient(MockClient):
        async def call_tool(self,name,args):
            if name=='get_participants':
                self.calls.append((name,args))
                return NS(is_error=False,content=[NS(text='[{"name":"Alex","email":"private@example.com"},{"name":"Nova (AI)"}]')])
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
        assert r.status_code==200 and r.json()=={'names':['Alex','Nova (AI)']}
        assert 'private@example.com' not in r.text
        assert ('get_participants',{}) in engine.calls
        c.post('/api/meetings/leave',headers=headers)
        assert c.get('/api/meetings/participants',headers=headers).status_code==409
