import asyncio
from types import SimpleNamespace as NS
import pytest
from openpresence.meetings import MeetingSession, transcript_text
from test_meetings import MockClient

class ContractClient(MockClient):
    async def call_tool(self,name,args):
        if name=='get_participants':
            return await super().call_tool(name,args)
        self.calls.append((name,args))
        if name=='join_meeting':
            assert args=={'meeting_url':'https://zoom.us/j/123','participant_name':'Nova (AI)','passcode':'xyz'}
        if name=='speak_text':
            return NS(is_error=False,content=[NS(text='Interrupted by detected speech. Spoken until now: "Hello..."')])
        return NS(is_error=False,content=[NS(text='OK')])

async def wait_connected(session):
    for _ in range(50):
        if session.state=='connected':return
        await asyncio.sleep(.01)
    raise AssertionError(session.status())

def test_upstream_join_contract_mute_chat_and_interrupt():
    async def run():
        client=ContractClient();session=MeetingSession(lambda name:client)
        await session.start('https://zoom.us/j/123','Nova',True,'xyz')
        try:
            await wait_connected(session)
            assert await session.command('mute')=={'muted':True}
            assert session.status()['muted'] is True
            with pytest.raises(ValueError,match='muted'):await session.command('speak','Hello')
            assert await session.command('unmute')=={'muted':False}
            assert await session.command('chat','Hello')=={'submitted':True}
            assert ('send_chat_message',{'message':'Hello'}) in client.calls
            result=await session.command('speak','Hello all')
            assert result['interrupted'] is True and result['submitted'] is False
        finally:await session.stop()
    asyncio.run(run())

def test_transcript_rejects_invalid_shape():
    with pytest.raises(ValueError):transcript_text([NS(text='{"error":"not a transcript"}')])


@pytest.mark.parametrize('url,limit', [
    ('https://meet.google.com/abc-defg-hij', 500),
    ('https://zoom.us/j/123', 1024),
])
def test_chat_requires_exact_reviewed_message_within_provider_limit(url, limit):
    async def run():
        client = MockClient()
        session = MeetingSession(lambda _: client)
        await session.start(url, 'Nova', True)
        try:
            await wait_connected(session)
            with pytest.raises(ValueError, match=str(limit)):
                await session.command('chat', 'a' * (limit + 1))
            approved = 'b' * limit
            assert await session.command('chat', approved) == {'submitted': True}
            assert [args for name, args in client.calls if name == 'send_chat_message'] == [{'message': approved}]
        finally:
            await session.stop()
    asyncio.run(run())


def test_failed_leave_is_not_reported_idle():
    class LeaveFailure(MockClient):
        async def call_tool(self,name,args):
            reply = await super().call_tool(name,args)
            reply.is_error = name=='leave_meeting'
            return reply
    async def run():
        client=LeaveFailure(); session=MeetingSession(lambda name:client)
        await session.start('https://zoom.us/j/123','Nova',True)
        await wait_connected(session)
        status=await session.stop()
        assert status['state']=='error' and status['leave_unconfirmed']
        assert 'confirm' in status['error'].lower()
        with pytest.raises(ValueError):await session.start('https://zoom.us/j/123','Nova',True)
    asyncio.run(run())


def test_addressed_question_only_direct_non_ai_questions():
    from openpresence.meetings import addressed_question
    assert addressed_question('Alex: Hey Nova, what is the deadline?', 'Nova')=='what is the deadline?'
    assert addressed_question('Alex: Nova, can you explain?\nBob: Hello', 'Nova') is None
    assert addressed_question('Orbit (AI): Nova, can you explain?', 'Nova') is None
    assert addressed_question('Alex: What does Nova think?', 'Nova') is None
    assert addressed_question('Alex: Nova, go ahead.', 'Nova') is None


def test_leaving_cancels_active_and_queued_commands_without_stale_connection():
    class SlowClient(MockClient):
        def __init__(self):super().__init__();self.speaking=asyncio.Event();self.leaving=asyncio.Event();self.finish_leave=asyncio.Event()
        async def call_tool(self,name,args):
            reply = await super().call_tool(name,args)
            if name=='speak_text':
                self.speaking.set();await asyncio.Event().wait()
            if name=='leave_meeting':
                self.leaving.set();await self.finish_leave.wait()
            return reply
    async def run():
        client=SlowClient();session=MeetingSession(lambda name:client)
        await session.start('https://zoom.us/j/123','Nova',True);await wait_connected(session)
        active=asyncio.create_task(session.command('speak','Approved reply'));await client.speaking.wait()
        queued=asyncio.create_task(session.command('chat','Queued reply'));await asyncio.sleep(0)
        stopping=asyncio.create_task(session.stop());await client.leaving.wait()
        try:
            assert session.state=='disconnecting'
            with pytest.raises(ValueError,match='No active'):await session.command('transcript')
            with pytest.raises(RuntimeError,match='ended'):await asyncio.wait_for(active,.2)
        finally:
            client.finish_leave.set();await stopping
            await asyncio.gather(active,queued,return_exceptions=True)
        assert isinstance(queued.exception(),RuntimeError)
        assert session.state=='idle'
        assert not any(name=='send_chat_message' for name,_ in client.calls)
    asyncio.run(run())
