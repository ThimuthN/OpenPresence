"""Controlled Joinly lobbies and explicit host verification. No live calls."""
import asyncio
from types import SimpleNamespace as NS

import pytest

from openpresence import meetings
from test_meetings import MockClient


class Lobby(MockClient):
    def __init__(self, *rosters):
        super().__init__()
        self.rosters = list(rosters)

    async def call_tool(self, name, args):
        if name != 'get_participants':
            return await super().call_tool(name, args)
        self.calls.append((name, args))
        result = self.rosters.pop(0) if len(self.rosters) > 1 else self.rosters[0]
        if isinstance(result, Exception):
            raise result
        if result == 'rejected':
            return NS(is_error=True)
        return NS(structured_content={'result': result})

    async def read_resource(self, name):
        pytest.fail('No transcript reads while waiting for admission.')


GUEST = {'name': 'Alex'}
BOT = {'name': 'Nova (AI)', 'infos': ['You']}
URL = 'https://zoom.us/j/123'


async def wait_for(session, state):
    async with asyncio.timeout(1):
        while session.state != state:
            assert not session.task.done(), session.status()
            await asyncio.sleep(.002)


@pytest.fixture(autouse=True)
def short_intervals(monkeypatch):
    monkeypatch.setattr(meetings, 'ADMISSION_INTERVAL', .025)


def test_waiting_retries_only_completed_roster_reads():
    async def run():
        engine = Lobby('rejected', [], [BOT], [GUEST, BOT])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start('https://ZOOM.US:443/j/123?pwd=abc', 'Nova', True)
        await wait_for(session, 'waiting')
        for action in ('speak', 'chat', 'unmute', 'transcript', 'participants'):
            with pytest.raises(ValueError):
                await session.command(action, 'Not yet')
        await wait_for(session, 'connected')
        assert engine.calls[0][1]['meeting_url'] == 'https://zoom.us/j/123?pwd=abc'
        await session.stop()
        assert [name for name, _ in engine.calls] == ['join_meeting'] + ['get_participants'] * 4 + ['leave_meeting']
    asyncio.run(run())


def test_google_meet_cannot_use_another_guests_ai_name_as_its_own():
    async def run():
        engine = Lobby([{'name': 'Nova (AI)'}, {'name': 'Somebody', 'infos': ['You', 'Muted']}])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start('https://meet.google.com/abc-defg-hij', 'Nova', True)
        try:
            await wait_for(session, 'error')
            assert 'AI' in session.error and 'Somebody' not in session.error
            assert engine.calls[-1][0] == 'leave_meeting'
        finally:
            await session.stop()
    asyncio.run(run())


def test_google_meet_preserves_self_marker_but_ignores_mute_changes():
    async def run():
        engine = Lobby(
            [GUEST, BOT],
            [GUEST, {'name': 'Nova (AI)', 'infos': ['You', 'Muted']}],
            [GUEST, {'name': 'Nova (AI)'}],
        )
        session = meetings.MeetingSession(lambda _: engine)
        await session.start('https://meet.google.com/abc-defg-hij', 'Nova', True)
        try:
            await wait_for(session, 'connected')
            assert await session.command('participants') == ['Alex', 'Nova (AI)']
            with pytest.raises(RuntimeError, match='consent'):
                await session.command('speak', 'Withheld')
            assert not any(name == 'speak_text' for name, _ in engine.calls)
        finally:
            await session.stop()
    asyncio.run(run())


@pytest.mark.parametrize('leave', [False, True])
def test_lobby_expiry_or_withdrawal_leaves_once(monkeypatch, leave):
    monkeypatch.setattr(meetings, 'ADMISSION_TIMEOUT', .08)

    async def run():
        engine = Lobby([])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'waiting')
        if leave:
            assert (await session.stop())['state'] == 'idle'
        else:
            await asyncio.wait_for(session.task, 1)
            assert session.state == 'error' and 'admission' in session.error
        assert [name for name, _ in engine.calls if name != 'get_participants'] == ['join_meeting', 'leave_meeting']
    asyncio.run(run())


@pytest.mark.parametrize('bad', [TimeoutError(), ConnectionError('Private detail'), [{}], None])
def test_uncertain_lobby_result_is_never_retried(bad):
    async def run():
        engine = Lobby(bad, [GUEST, BOT])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and 'Private detail' not in session.error
        assert [name for name, _ in engine.calls] == ['join_meeting', 'get_participants', 'leave_meeting']
    asyncio.run(run())


def test_confirmation_is_explicit_one_time_and_bound_to_one_call():
    async def run():
        engine = Lobby([GUEST])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'confirming')
        old = session.status()['visibility_id']
        assert session.status()['expected_name'] == 'Nova (AI)'
        with pytest.raises(ValueError):
            await session.command('chat', 'Not yet')
        with pytest.raises(ValueError):
            await session.confirm_visible(old, False)
        await session.stop()
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'confirming')
        with pytest.raises(ValueError):
            await session.confirm_visible(old, True)
        current = session.status()['visibility_id']
        result = await session.confirm_visible(current, True)
        assert result['state'] == 'connected' and 'visibility_id' not in result
        with pytest.raises(ValueError):
            await session.confirm_visible(current, True)
        await session.stop()
        assert sum(name == 'get_participants' for name, _ in engine.calls) == 3
    asyncio.run(run())


def test_roster_change_at_confirmation_discards_approval():
    async def run():
        engine = Lobby([GUEST], [GUEST, {'name': 'Late arrival'}])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'confirming')
        with pytest.raises(RuntimeError):
            await session.confirm_visible(session.status()['visibility_id'], True)
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and engine.calls[-1][0] == 'leave_meeting'
    asyncio.run(run())


def test_visibility_confirmation_expires(monkeypatch):
    monkeypatch.setattr(meetings, 'VISIBILITY_TIMEOUT', .06)

    async def run():
        engine = Lobby([GUEST, BOT, BOT])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await asyncio.wait_for(session.task, 1)
        assert session.state == 'error' and 'visible' in session.error
        assert engine.calls[-1][0] == 'leave_meeting'
    asyncio.run(run())


def test_withdrawing_during_confirmation_interrupts_fresh_roster_read():
    class SlowRoster(Lobby):
        async def call_tool(self, name, args):
            if name == 'get_participants' and any(tool == name for tool, _ in self.calls):
                self.reading.set()
                await asyncio.Event().wait()
            return await super().call_tool(name, args)

    async def run():
        engine = SlowRoster([GUEST])
        engine.reading = asyncio.Event()
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'confirming')
        token = session.status()['visibility_id']
        confirmation = asyncio.create_task(session.confirm_visible(token, True))
        await asyncio.wait_for(engine.reading.wait(), 1)
        with pytest.raises(ValueError):
            await session.confirm_visible(token, True)
        with pytest.raises(ValueError):
            await session.command('speak', 'Do not send')
        assert (await session.stop())['state'] == 'idle'
        with pytest.raises(RuntimeError):
            await asyncio.wait_for(confirmation, 1)
        assert [tool for tool, _ in engine.calls] == ['join_meeting', 'get_participants', 'leave_meeting']
    asyncio.run(run())


@pytest.mark.parametrize('lost', [[], 'rejected'])
def test_empty_or_rejected_roster_after_admission_ends_call(lost):
    async def run():
        engine = Lobby([GUEST, BOT], lost, [GUEST, BOT])
        session = meetings.MeetingSession(lambda _: engine)
        await session.start(URL, 'Nova', True)
        await wait_for(session, 'connected')
        with pytest.raises(RuntimeError):
            await session.command('chat', 'Never sent')
        await session.task
        assert session.state == 'error'
        assert [tool for tool, _ in engine.calls] == [
            'join_meeting', 'get_participants', 'get_participants', 'leave_meeting']
    asyncio.run(run())


@pytest.mark.parametrize('admitted', [True, False])
def test_lost_controller_ends_call_and_stale_tab_cannot_stop_next_call(monkeypatch, admitted):
    monkeypatch.setattr(meetings, 'CONTROLLER_TIMEOUT', .15)

    async def run():
        engine = Lobby([GUEST, BOT] if admitted else [])
        session = meetings.MeetingSession(lambda _: engine)
        old = (await session.start(URL, 'Nova', True))['controller_id']
        await wait_for(session, 'connected' if admitted else 'waiting')
        assert 'controller_id' not in session.status()
        first = session._expiry
        session.renew_controller(old)
        assert first.cancelled()
        renewed = session._expiry
        session.renew_controller('different tab')
        assert session._expiry is renewed
        await asyncio.wait_for(asyncio.gather(session.task, return_exceptions=True), 1)
        assert session.state == 'error' and 'controls' in session.error
        assert session.controller_id is None and session._expiry is None
        assert sum(name == 'leave_meeting' for name, _ in engine.calls) == 1
        current = (await session.start(URL, 'Nova', True))['controller_id']
        await wait_for(session, 'connected' if admitted else 'waiting')
        with pytest.raises(ValueError):
            await session.stop(old)
        session._controller_lost(old)
        assert session.controller_id == current and not session.task.done()
        assert (await session.stop(current))['state'] == 'idle'
        assert sum(name == 'leave_meeting' for name, _ in engine.calls) == 2
    asyncio.run(run())
