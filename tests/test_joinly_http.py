"""Controlled real HTTP server exercising the stateful Joinly wire contract."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from openpresence.joinly_http import JoinlyHttpClient
from openpresence.meetings import MeetingSession
from test_meeting_contract import wait_connected


@pytest.fixture
def roster():
    return [{'name':'Alex','email':'fixture@example.com'}, {'name':'Nova (AI)','infos':['You']}]


@pytest.fixture
def engine(roster):
    events=[]
    cancelled=threading.Event()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,body=b'',mime='application/json',session=False):
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(body)))
            if session:self.send_header('Mcp-Session-Id','fixture-session')
            self.end_headers();self.wfile.write(body)
        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            method=data['method'];events.append(data)
            assert self.path=='/mcp/'
            assert 'text/event-stream' in self.headers['Accept'] and 'application/json' in self.headers['Accept']
            assert json.loads(self.headers['joinly-settings'])['name']=='Nova (AI)'
            if method=='initialize':
                assert self.headers.get('Mcp-Session-Id') is None
                result={'protocolVersion':'2025-06-18','capabilities':{'tools':{},'resources':{}},'serverInfo':{'name':'fixture','version':'1'}}
            else:
                assert self.headers['Mcp-Session-Id']=='fixture-session'
                assert self.headers['MCP-Protocol-Version']=='2025-06-18'
                if method=='notifications/initialized':self.reply(202);return
                if method=='notifications/cancelled':
                    cancelled.set()
                    self.reply(202)
                    return
                if method=='resources/read':
                    assert data['params']['uri']=='transcript://live'
                    result={'contents':[{'uri':'transcript://live','mimeType':'application/json','text':json.dumps({'segments':[{'speaker':'Alex','text':'Hello'}]})}]}
                elif method=='tools/call':
                    tool=data['params']['name'];args=data['params']['arguments']
                    if tool=='join_meeting':assert args['participant_name']=='Nova (AI)' and args['passcode']=='pass'
                    if tool=='speak_text' and args['text']=='Held for roster test':
                        roster.append({'name':'New guest'})
                        cancelled.wait(4)
                        return
                    result={'content':[{'type':'text','text':'Interrupted by detected speech. Spoken until now: Hello' if tool=='speak_text' else 'OK'}],'isError':tool=='send_chat_message'}
                    if tool=='get_participants':result={'content':[],'structuredContent':{'result':roster}}
                else:raise AssertionError(method)
            message=json.dumps({'jsonrpc':'2.0','id':data['id'],'result':result}).encode()
            if method=='resources/read':
                self.reply(200,b'id: 1\ndata: \n\ndata: {"jsonrpc":"2.0","method":"notifications/message","params":{}}\n\ndata: '+message+b'\n\n','text/event-stream')
            else:self.reply(200,message,session=method=='initialize')
        def do_DELETE(self):
            assert self.headers['Mcp-Session-Id']=='fixture-session';events.append({'method':'DELETE'});self.reply(200)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield f'http://127.0.0.1:{server.server_port}/mcp/',events
    finally:server.shutdown();server.server_close();thread.join()


def test_local_http_transport_meeting_lifecycle(engine):
    url,events=engine
    async def run():
        session=MeetingSession(lambda name:JoinlyHttpClient(name,url=url))
        await session.start('https://zoom.us/j/123','Nova',True,'pass')
        for _ in range(100):
            if session.state=='connected':break
            if session.state=='error':raise AssertionError(session.status())
            await asyncio.sleep(.02)
        assert session.state=='connected'
        assert await session.command('transcript')=='Alex: Hello'
        assert await session.command('participants')==['Alex','Nova (AI)']
        assert await session.command('speak','Approved reply')=={'submitted':False,'interrupted':True}
        with pytest.raises(RuntimeError):await session.command('chat','Rejected')
        assert await session.command('mute')=={'muted':True}
        assert (await session.stop())['state']=='idle'
    asyncio.run(run())
    assert [e['method'] for e in events][:2]==['initialize','notifications/initialized']
    assert events[-2]['params']['name']=='leave_meeting' and events[-1]['method']=='DELETE'


def test_changed_roster_closes_http_session_without_sending(engine, roster):
    url, events = engine

    async def run():
        session = MeetingSession(lambda name: JoinlyHttpClient(name, url=url))
        await session.start('https://zoom.us/j/123', 'Nova', True, 'pass')
        await wait_connected(session)
        roster.append({'name':'Late arrival'})
        with pytest.raises(RuntimeError, match='consent'):
            await session.command('speak', 'Do not send')
        await asyncio.wait_for(session.task, 2)
        assert session.state == 'error' and not session.leave_unconfirmed

    asyncio.run(run())
    assert [e['params']['name'] for e in events if e['method']=='tools/call'] == [
        'join_meeting', 'get_participants', 'get_participants', 'leave_meeting']
    assert events[-1]['method'] == 'DELETE'


def test_late_arrival_cancels_current_speech_request_before_http_departure(engine, monkeypatch):
    url, events = engine
    monkeypatch.setattr('openpresence.meetings.ROSTER_INTERVAL', .06)

    async def run():
        session = MeetingSession(lambda name: JoinlyHttpClient(name, url=url))
        await session.start('https://zoom.us/j/123', 'Nova', True, 'pass')
        try:
            await wait_connected(session)
            with pytest.raises(RuntimeError, match='consent'):
                await asyncio.wait_for(session.command('speak', 'Held for roster test'), 3)
            await asyncio.wait_for(session.task, 2)
            assert session.state == 'error' and not session.leave_unconfirmed
        finally:
            await session.stop()

    asyncio.run(run())
    speeches = [event for event in events if event.get('params', {}).get('name') == 'speak_text']
    assert len(speeches) == 1
    assert events[-3]['method'] == 'notifications/cancelled'
    assert events[-3]['params']['requestId'] == speeches[0]['id']
    assert events[-2]['params']['name'] == 'leave_meeting'
    assert events[-1]['method'] == 'DELETE'


def test_lobby_wait_and_visibility_on_one_http_session(engine, roster, monkeypatch):
    url, events = engine
    roster.clear()
    monkeypatch.setattr('openpresence.meetings.ADMISSION_INTERVAL', .03)

    async def run():
        session = MeetingSession(lambda name: JoinlyHttpClient(name, url=url))
        await session.start('https://zoom.us/j/123', 'Nova', True, 'pass')
        try:
            async with asyncio.timeout(3):
                while sum(e.get('params', {}).get('name') == 'get_participants' for e in events) < 2:
                    await asyncio.sleep(.01)
                assert session.state == 'waiting'
                roster.append({'name': 'Alex'})
                while session.state != 'confirming':
                    await asyncio.sleep(.01)
                await session.confirm_visible(session.status()['visibility_id'], True)
                assert session.state == 'connected'
        finally:
            await session.stop()

    asyncio.run(run())
    tools = [e['params']['name'] for e in events if e['method'] == 'tools/call']
    assert [t for t in tools if t != 'get_participants'] == ['join_meeting', 'leave_meeting']
    assert sum(e['method'] == 'initialize' for e in events) == 1
    assert events[-1]['method'] == 'DELETE'


@pytest.mark.parametrize('result', [{}, {'content': [], 'isError': None}])
def test_incomplete_tool_result_is_not_confirmation(result):
    async def run():
        client = JoinlyHttpClient('Nova')

        async def request(method, params):
            return result

        client._request = request
        with pytest.raises(RuntimeError):
            await client.call_tool('leave_meeting', {})
    asyncio.run(run())


def test_transport_rejects_arbitrary_tools_and_remote_hosts():
    with pytest.raises(ValueError):JoinlyHttpClient('Nova',url='https://example.org/mcp/')
    async def run():
        client=JoinlyHttpClient('Nova')
        with pytest.raises(ValueError):await client.call_tool('arbitrary_tool',{})
        with pytest.raises(ValueError):await client.read_resource('file:///secret')
    asyncio.run(run())


def test_optional_sdk_client_preserves_the_same_loopback_boundary(monkeypatch):
    import sys
    from types import SimpleNamespace
    import httpx
    from openpresence import meetings

    class FakeClient:
        def __init__(self, transport):
            self.transport = transport

    monkeypatch.setitem(sys.modules, 'fastmcp', SimpleNamespace(Client=FakeClient))
    monkeypatch.setitem(sys.modules, 'fastmcp.client.transports', SimpleNamespace(
        StreamableHttpTransport=lambda **kwargs: kwargs))
    transport = meetings.make_client('Nova (AI)').transport
    assert transport['url'] == meetings.MCP_URL
    factory = transport['httpx_client_factory']

    async def run():
        # FastMCP 2.14 requests redirects. Older releases pass no such flag.
        for options in ({}, {'follow_redirects': True}):
            async with factory(headers=transport['headers'], **options) as client:
                assert not client.trust_env and not client.follow_redirects
                assert json.loads(client.headers['joinly-settings']) == {'name': 'Nova (AI)'}
                guard, = client.event_hooks['request']
                await guard(httpx.Request('POST', meetings.MCP_URL))
                for url in ('https://example.invalid/mcp/', 'http://127.0.0.1:9000/mcp/'):
                    with pytest.raises(ValueError, match='local'):
                        await guard(httpx.Request('POST', url))
    asyncio.run(run())

@pytest.mark.parametrize('failure',['missing-session','wrong-id','truncated-sse','redirect'])
def test_bad_handshake_fails_closed_without_retry(failure):
    import httpx
    calls=[]
    def handler(request):
        data=json.loads(request.content) if request.method=='POST' else {}
        calls.append((request.method,str(request.url),data.get('method')))
        if request.method=='DELETE':return httpx.Response(200)
        response={'jsonrpc':'2.0','id':data['id']+(1 if failure=='wrong-id' else 0),'result':{'protocolVersion':'2025-11-25','capabilities':{}}}
        headers={} if failure=='missing-session' else {'Mcp-Session-Id':'fixture'}
        if failure=='redirect':return httpx.Response(302,headers={'location':'https://example.org/mcp/'})
        if failure=='truncated-sse':return httpx.Response(200,headers={**headers,'content-type':'text/event-stream'},content=b'data: {"jsonrpc":"2.0"}\n')
        return httpx.Response(200,headers=headers,json=response)
    async def run():
        client=JoinlyHttpClient('Nova',transport=httpx.MockTransport(handler))
        with pytest.raises(RuntimeError):
            async with client:pytest.fail('Handshake should fail')
        assert client.http is None
    asyncio.run(run())
    assert [x[2] for x in calls if x[0]=='POST']==['initialize']
    assert all('127.0.0.1' in x[1] for x in calls)


def test_response_budget_applies_to_sse_and_json(monkeypatch):
    import httpx
    from openpresence import joinly_http
    monkeypatch.setattr(joinly_http,'MAX_RESPONSE',100)
    def handler(req):
        if req.method=='DELETE':return httpx.Response(200)
        return httpx.Response(200,headers={'content-type':'text/event-stream','Mcp-Session-Id':'fixture'},content=b'data: '+b'x'*101+b'\n\n')
    async def run():
        with pytest.raises(RuntimeError,match='limit'):
            async with JoinlyHttpClient('Nova',transport=httpx.MockTransport(handler)):pass
    asyncio.run(run())


def test_contract_inspection_only_discovers_and_never_executes():
    import httpx
    from openpresence.joinly_http import REQUIRED_TOOL_ARGS
    seen=[]
    def handler(req):
        if req.method=='DELETE':return httpx.Response(200)
        data=json.loads(req.content);method=data['method'];seen.append(method)
        if method=='notifications/initialized':return httpx.Response(202)
        if method=='initialize':
            result={'protocolVersion':'2025-06-18','capabilities':{},'serverInfo':{'name':'joinly','version':'fixture'}}
        elif method=='tools/list':
            items=list(REQUIRED_TOOL_ARGS.items())
            part=items[3:] if data['params'].get('cursor')=='next' else items[:3]
            result={'tools':[{'name':name,'inputSchema':{'type':'object','properties':{arg:{} for arg in args}}} for name,args in part]}
            if not data['params']:result['nextCursor']='next'
        elif method=='resources/list':result={'resources':[{'uri':'transcript://live'}]}
        else:raise AssertionError(method)
        return httpx.Response(200,headers={'Mcp-Session-Id':'fixture'},json={'jsonrpc':'2.0','id':data['id'],'result':result})
    async def run():
        async with JoinlyHttpClient('Compatibility check',transport=httpx.MockTransport(handler)) as c:
            report=await c.inspect_contract()
            assert report['compatible'] and report['missing_tools']==[] and report['incompatible_tools']==[]
            assert report['transcript_resource'] is True and report['protocol']=='2025-06-18'
    asyncio.run(run())
    assert seen==['initialize','notifications/initialized','tools/list','tools/list','resources/list']


def test_contract_inspection_detects_missing_or_changed_inputs():
    import httpx
    def handler(req):
        if req.method=='DELETE':return httpx.Response(200)
        data=json.loads(req.content);method=data['method']
        if method=='notifications/initialized':return httpx.Response(202)
        if method=='initialize':result={'protocolVersion':'2025-06-18','capabilities':{}}
        elif method=='tools/list':result={'tools':[{'name':'join_meeting','inputSchema':{'type':'object','properties':{'url':{}}}}]}
        elif method=='resources/list':result={'resources':[]}
        else:raise AssertionError(method)
        return httpx.Response(200,headers={'Mcp-Session-Id':'fixture'},json={'jsonrpc':'2.0','id':data['id'],'result':result})
    async def run():
        async with JoinlyHttpClient('Compatibility check',transport=httpx.MockTransport(handler)) as c:
            report=await c.inspect_contract()
            assert report['compatible'] is False
            assert 'speak_text' in report['missing_tools']
            assert 'join_meeting' in report['incompatible_tools']
            assert report['transcript_resource'] is False
    asyncio.run(run())


def test_owner_preflight_is_consent_gated_and_never_joins(monkeypatch):
    import importlib
    from fastapi.testclient import TestClient
    from openpresence import joinly_http
    module=importlib.import_module('openpresence.app')
    events=[]
    class Probe:
        def __init__(self,name):events.append(name)
        async def __aenter__(self):return self
        async def __aexit__(self,*args):events.append('closed')
        async def inspect_contract(self):
            assert module.meeting.lock.locked()
            return {'compatible':True,'protocol':'2025-06-18','missing_tools':[],
                    'incompatible_tools':[],'transcript_resource':True}
    monkeypatch.setattr(joinly_http,'JoinlyHttpClient',Probe)
    session=MeetingSession(lambda name:None)
    monkeypatch.setattr(module,'meeting',session)
    with TestClient(module.app) as client:
        headers={'x-op-token':module.TOKEN}
        path='/api/meetings/preflight'
        assert client.post(path,json={'consent':True}).status_code==403
        assert client.post(path,headers=headers,json={}).status_code==400
        assert not events
        session.state='connected'
        assert client.post(path,headers=headers,json={'consent':True}).status_code==409
        session.state='idle'
        assert client.post(path,headers=headers,json={'consent':True}).json()['compatible']
        assert events==['OpenPresence compatibility check (AI)','closed']
        assert session.state=='idle' and session.task is None


def test_contract_inspection_rejects_repeated_cursor():
    import httpx
    def handler(req):
        if req.method=='DELETE':return httpx.Response(200)
        data=json.loads(req.content)
        if data['method']=='notifications/initialized':return httpx.Response(202)
        if data['method']=='initialize':result={'protocolVersion':'2025-06-18'}
        elif data['method']=='tools/list':result={'tools':[],'nextCursor':'repeat'}
        else:raise AssertionError(data['method'])
        return httpx.Response(200,headers={'Mcp-Session-Id':'fixture'},json={'jsonrpc':'2.0','id':data['id'],'result':result})
    async def run():
        async with JoinlyHttpClient('Compatibility check',transport=httpx.MockTransport(handler)) as c:
            with pytest.raises(RuntimeError,match='cursor'):
                await c.inspect_contract()
    asyncio.run(run())
