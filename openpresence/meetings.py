"""Single trusted local Joinly MCP session. No external tools or automatic speech."""
import asyncio
import json
import re
from urllib.parse import urlsplit
from contextlib import suppress

MCP_URL = 'http://127.0.0.1:8000/mcp/'


def meeting_provider(url: str) -> str:
    try:
        u = urlsplit(url)
        host = u.hostname or ''
        if u.scheme != 'https' or u.username or u.password or u.port not in (None,443) or any(c.isspace() for c in url) or '\\' in url:
            raise ValueError
        if host == 'meet.google.com' and re.fullmatch(r'/[a-z]{3}-[a-z]{4}-[a-z]{3}/?',u.path):
            return 'Google Meet'
        if (host == 'zoom.us' or host.endswith('.zoom.us') or host == 'zoom.com' or host.endswith('.zoom.com')) and re.match(r'/(?:j/\d+|wc/(?:join/)?\d+|my/[\w.-]+)(?:/|$)',u.path):
            return 'Zoom'
        if host in {'teams.microsoft.com','teams.live.com','teams.cloud.microsoft'} and (u.path.startswith('/l/meetup-join/') or u.path.startswith('/meet/')):
            return 'Microsoft Teams'
    except ValueError:
        pass
    raise ValueError('Paste an HTTPS Google Meet, Zoom or Microsoft Teams invitation link.')


def make_client(name):
    from fastmcp import Client
    from fastmcp.client.transports import StreamableHttpTransport
    return Client(StreamableHttpTransport(url=MCP_URL, headers={'joinly-settings':json.dumps({'name':name})}))


def transcript_text(resource):
    """Upstream transcript://live resource returns JSON with segments."""
    data = json.loads(resource[0].text)
    segments = data.get('segments', [])
    if not isinstance(segments,list):
        raise ValueError('Unexpected transcript format')
    return '\n'.join(f"{str(s.get('speaker') or 'Participant')[:80]}: {str(s.get('text',''))[:1500]}" for s in segments[-60:] if isinstance(s,dict))[-12000:]


def check_result(result):
    if getattr(result, 'is_error', False) or getattr(result, 'isError', False):
        raise RuntimeError('Meeting engine rejected command.')
    return result


class MeetingSession:
    def __init__(self, factory=make_client):
        self.factory = factory
        self.task = None
        self.queue = None
        self.state = 'idle'
        self.provider = None
        self.error = None
        self.lock = asyncio.Lock()

    def status(self):
        return {'state':self.state,'provider':self.provider,'error':self.error}

    async def start(self,url,name,consent):
        provider=meeting_provider(url)
        if not name.strip():
            raise ValueError('Enter an agent name.')
        if not consent:
            raise ValueError('Confirm consent before joining.')
        async with self.lock:
            if self.task and not self.task.done():
                raise ValueError('Leave your current meeting first.')
            self.queue=asyncio.Queue(maxsize=4)
            self.state='connecting'; self.error=None; self.provider=provider
            self.task=asyncio.create_task(self._run(url, name.strip()[:60]+' (AI)'))
        return self.status()

    async def _run(self,url,name):
        joined=False
        active=None
        try:
            async with self.factory(name) as client:
                try:
                    check_result(await asyncio.wait_for(client.call_tool('join_meeting',{'meeting_url':url}),120))
                    joined=True; self.state='connected'
                    while True:
                        action,payload,active=await self.queue.get()
                        if active.cancelled():
                            active=None; continue
                        try:
                            if action=='transcript':
                                result=transcript_text(await asyncio.wait_for(client.read_resource('transcript://live'),15))
                            elif action=='speak':
                                self.state='speaking'
                                check_result(await asyncio.wait_for(client.call_tool('speak_text',{'text':payload}),60))
                                result={'submitted':True}
                            else:
                                raise ValueError('Unsupported command')
                            if not active.done(): active.set_result(result)
                        except Exception:
                            if not active.done(): active.set_exception(RuntimeError('Meeting command failed; check the local engine and meeting.'))
                        finally:
                            self.state='connected'; active=None
                finally:
                    if joined:
                        with suppress(Exception):
                            await asyncio.wait_for(client.call_tool('leave_meeting',{}),10)
        except asyncio.CancelledError:
            raise
        except ImportError:
            self.error='Install the optional meeting dependencies first.'; self.state='error'
        except Exception:
            self.error='Joinly could not connect or join. Start the local meeting engine and check host admission.'; self.state='error'
        finally:
            if active and not active.done(): active.set_exception(RuntimeError('Meeting ended.'))
            while self.queue and not self.queue.empty():
                _,_,future=self.queue.get_nowait()
                if not future.done(): future.set_exception(RuntimeError('Meeting ended.'))

    async def command(self,action,payload=None):
        if self.state not in {'connected','speaking'} or not self.task or self.task.done():
            raise ValueError('No active meeting connection.')
        future=asyncio.get_running_loop().create_future()
        try: self.queue.put_nowait((action,payload,future))
        except asyncio.QueueFull: raise ValueError('Meeting is busy. Try again shortly.') from None
        return await asyncio.wait_for(future,75)

    async def stop(self):
        async with self.lock:
            if self.task and not self.task.done():
                self.state='disconnecting'; self.task.cancel()
                with suppress(asyncio.CancelledError): await self.task
            self.task=None; self.state='idle'; self.provider=None; self.error=None
        return self.status()
