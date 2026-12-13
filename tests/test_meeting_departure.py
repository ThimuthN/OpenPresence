"""Uncertain engine operations must not leave a usable connected session."""
import asyncio

import pytest

from openpresence.meetings import MeetingSession
from test_meetings import MockClient
from test_meeting_contract import wait_connected


@pytest.mark.parametrize('failure', [ConnectionError, TimeoutError, ValueError])
def test_transport_failure_ends_session_and_discards_queue(failure):
    class Client(MockClient):
        async def call_tool(self, name, args):
            reply = await super().call_tool(name, args)
            if name == 'speak_text':
                started.set()
                await release.wait()
                raise failure('private engine details')
            return reply

    async def run():
        nonlocal started, release
        started, release = asyncio.Event(), asyncio.Event()
        client = Client()
        session = MeetingSession(lambda name: client)
        await session.start('https://zoom.us/j/123', 'Nova', True)
        await wait_connected(session)
        speaking = asyncio.create_task(session.command('speak', 'Approved'))
        await started.wait()
        queued = asyncio.create_task(session.command('chat', 'Must not send'))
        await asyncio.sleep(0)
        release.set()
        results = await asyncio.gather(speaking, queued, return_exceptions=True)
        assert all(isinstance(result, RuntimeError) for result in results)
        await session.task
        assert session.state == 'error'
        assert not session.leave_unconfirmed
        assert 'private engine details' not in session.error
        assert [name for name, _ in client.calls] == [
            'join_meeting', 'get_participants', 'get_participants', 'speak_text', 'leave_meeting']
        with pytest.raises(ValueError, match='No active'):
            await session.command('speak', 'Later')

    started = release = None
    asyncio.run(run())


@pytest.mark.parametrize('cancel_active', [True, False])
def test_command_cancellation_leaves_only_for_an_active_operation(cancel_active):
    class Client(MockClient):
        async def call_tool(self, name, args):
            reply = await super().call_tool(name, args)
            if name == 'speak_text':
                started.set()
                await release.wait()
            return reply

    async def run():
        nonlocal started, release
        started, release = asyncio.Event(), asyncio.Event()
        client = Client()
        session = MeetingSession(lambda name: client)
        await session.start('https://zoom.us/j/123', 'Nova\nGuest', True)
        await wait_connected(session)
        assert client.calls[0][1]['participant_name'] == 'Nova Guest (AI)'
        speaking = asyncio.create_task(session.command('speak', 'Approved'))
        await started.wait()
        queued = asyncio.create_task(session.command('chat', 'Do not send'))
        await asyncio.sleep(0)
        target = speaking if cancel_active else queued
        target.cancel()
        with pytest.raises(asyncio.CancelledError):
            await target
        if cancel_active:
            assert session.state == 'idle'
            assert isinstance((await asyncio.gather(queued, return_exceptions=True))[0], RuntimeError)
        else:
            assert session.state == 'speaking'
            release.set()
            assert await speaking == {'submitted': True}
            await session.stop()
        assert not any(name == 'send_chat_message' for name, _ in client.calls)

    started = release = None
    asyncio.run(run())


def test_cancelled_stop_does_not_cancel_departure_or_allow_another_join():
    class Client(MockClient):
        async def call_tool(self, name, args):
            reply = await super().call_tool(name, args)
            if name == 'leave_meeting':
                leaving.set()
                await release.wait()
            return reply

    async def run():
        nonlocal leaving, release
        leaving, release = asyncio.Event(), asyncio.Event()
        client = Client()
        session = MeetingSession(lambda name: client)
        await session.start('https://zoom.us/j/123', 'Nova', True)
        await wait_connected(session)
        stopping = asyncio.create_task(session.stop())
        await leaving.wait()
        stopping.cancel()
        with pytest.raises(asyncio.CancelledError):
            await stopping
        assert session.state == 'disconnecting'
        with pytest.raises(ValueError):
            await session.start('https://zoom.us/j/456', 'Nova', True)
        second_stop = asyncio.create_task(session.stop())
        await asyncio.sleep(0)
        release.set()
        await second_stop
        assert session.state == 'idle'
        assert not session.leave_unconfirmed
        assert sum(name == 'leave_meeting' for name, _ in client.calls) == 1

    leaving = release = None
    asyncio.run(run())
