"""Single trusted local Joinly MCP session. No external tools or automatic speech."""
import asyncio
import json
import re
from collections import Counter
from urllib.parse import urlsplit

MCP_URL = 'http://127.0.0.1:8000/mcp/'
ROSTER_INTERVAL = 5
MAX_PARTICIPANTS = 200


def meeting_provider(url: str) -> str:
    try:
        u = urlsplit(url)
        host = u.hostname or ''
        if (u.scheme != 'https' or u.username is not None or u.password is not None
                or u.port not in (None,443) or not url.isprintable()
                or any(c.isspace() for c in url) or '\\' in url):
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
    try:
        from fastmcp import Client
        from fastmcp.client.transports import StreamableHttpTransport
    except ImportError:
        from .joinly_http import JoinlyHttpClient
        return JoinlyHttpClient(name, url=MCP_URL)
    return Client(StreamableHttpTransport(url=MCP_URL, headers={'joinly-settings':json.dumps({'name':name})}))


def transcript_text(resource):
    """Upstream transcript://live resource returns JSON with segments."""
    if not resource or not isinstance(getattr(resource[0], 'text', None), str) or len(resource[0].text) > 2_000_000:
        raise ValueError('Unexpected or oversized transcript')
    data = json.loads(resource[0].text)
    segments = data.get('segments') if isinstance(data,dict) else None
    if not isinstance(segments,list):
        raise ValueError('Unexpected transcript format')
    # Each segment must remain a single attributed line. Do not permit a
    # newline in speech or a name to fabricate an additional speaker turn.
    lines = []
    for segment in segments[-60:]:
        if not isinstance(segment, dict) or not isinstance(segment.get('text'), str):
            continue
        speaker = segment.get('speaker')
        if speaker is not None and not isinstance(speaker, str):
            continue
        name = ' '.join((speaker or 'Participant').split()).replace(':', '∶')[:80] or 'Participant'
        text = ' '.join(segment['text'].split())[:1500]
        if text:
            lines.append(f'{name}: {text}')
    # Drop whole oldest turns, not a prefix that could corrupt attribution.
    while sum(len(line)+1 for line in lines) > 12000:
        lines.pop(0)
    return '\n'.join(lines)



def participant_names(result):
    """Read Joinly's participant list, retaining only bounded display names."""
    payload = getattr(result, 'structured_content', None)
    if payload is None:
        payload = getattr(result, 'structuredContent', None)
    if payload is None:
        content = getattr(result, 'content', None)
        if not isinstance(content, list) or not 1 <= len(content) <= MAX_PARTICIPANTS:
            raise ValueError('Unexpected participant list.')
        values = []
        for part in content:
            text = getattr(part, 'text', None)
            if not isinstance(text, str) or len(text) > 200_000:
                raise ValueError('Unexpected participant list.')
            values.append(json.loads(text))
        payload = values[0] if len(values)==1 else values
    # MCP SDKs wrap non-object tool results; Joinly uses a RootModel list.
    if isinstance(payload, dict):
        if 'result' in payload:
            payload = payload['result']
        elif 'root' in payload:
            payload = payload['root']
        elif 'name' in payload:
            payload = [payload]
    # Truncating names or dropping excess entries could hide a roster change.
    if not isinstance(payload, list) or not 1 <= len(payload) <= MAX_PARTICIPANTS:
        raise ValueError('Unexpected participant list.')
    names = []
    for participant in payload:
        if not isinstance(participant, dict) or not isinstance(participant.get('name'), str):
            raise ValueError('Unexpected participant list.')
        name = ' '.join(participant['name'].split())
        if not 1 <= len(name) <= 120:
            raise ValueError('Unexpected participant name.')
        names.append(name)
    return names


def addressed_question(transcript, name):
    """Conservative direct-address heuristic, not an identity or consent check."""
    line=transcript.strip().split('\n')[-1]
    speaker, sep, text=line.partition(': ')
    if not sep or '(ai)' in speaker.casefold() or not name.strip():
        return None
    match=re.fullmatch(r'(?:hey\s+)?'+re.escape(name.strip())+r'[, :]+(.{1,1500}\?)',text.strip(),re.IGNORECASE)
    return match.group(1) if match else None


class MeetingCommandRejected(RuntimeError):
    """A completed tool rejection, rather than an uncertain transport outcome."""


def check_result(result):
    if getattr(result, 'is_error', False) or getattr(result, 'isError', False):
        raise MeetingCommandRejected('Meeting engine rejected command.')
    return result


class MeetingSession:
    def __init__(self, factory=make_client):
        self.factory = factory
        self.task = None
        self.queue = None
        self.state = 'idle'
        self.provider = None
        self.error = None
        self.muted = False
        self.leave_unconfirmed = False
        self.name = None
        self.active_command = None
        self.lock = asyncio.Lock()

    def status(self):
        return {'state':self.state,'provider':self.provider,'error':self.error,'muted':self.muted,'leave_unconfirmed':self.leave_unconfirmed}

    async def start(self,url,name,consent,passcode=None):
        provider=meeting_provider(url)
        name=' '.join(name.split())
        if not name:
            raise ValueError('Enter an agent name.')
        # Controls can truncate or reorder the visible "(AI)" disclosure in a client.
        if re.search(r'[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]', name):
            raise ValueError('Remove hidden controls from the agent name before joining.')
        if consent is not True:
            raise ValueError('Confirm consent before joining.')
        async with self.lock:
            if self.leave_unconfirmed:
                raise ValueError('Previous departure is unconfirmed. Verify the bot is gone, stop the engine and restart OpenPresence.')
            if self.task and not self.task.done():
                raise ValueError('Leave your current meeting first.')
            self.queue=asyncio.Queue(maxsize=4)
            self.state='connecting'; self.error=None; self.provider=provider; self.muted=False
            self.name=name.strip()[:60]
            self.task=asyncio.create_task(self._run(url, self.name+' (AI)', passcode))
        return self.status()

    async def _check_roster(self, client, expected=None):
        """Detect reported changes. Display names cannot establish identity or consent."""
        try:
            reply = await asyncio.wait_for(client.call_tool('get_participants', {}), 5)
            names = participant_names(check_result(reply))
        except Exception:
            self.error = 'Could not verify the participant list. Check the call and confirm consent again before rejoining.'
            raise RuntimeError(self.error) from None
        if expected is not None and Counter(names) != expected:
            self.error = 'The participant list changed. Confirm everyone’s consent again before rejoining.'
            raise RuntimeError(self.error)
        return names

    async def _run(self,url,name,passcode):
        join_attempted=False
        active=None
        try:
            async with self.factory(name) as client:
                try:
                    join_attempted=True
                    check_result(await asyncio.wait_for(client.call_tool('join_meeting',{'meeting_url':url,'participant_name':name,'passcode':passcode}),120))
                    roster = Counter(await self._check_roster(client))
                    self.state='connected'
                    while True:
                        # Serialize polling with MCP commands and departure.
                        try:
                            async with asyncio.timeout(ROSTER_INTERVAL):
                                action,payload,active=await self.queue.get()
                        except TimeoutError:
                            await self._check_roster(client, roster)
                            continue
                        if active.cancelled():
                            active=None; continue
                        self.active_command=active
                        try:
                            if action in {'transcript', 'speak', 'chat', 'unmute'}:
                                await self._check_roster(client, roster)
                            if action=='transcript':
                                result=transcript_text(await asyncio.wait_for(client.read_resource('transcript://live'),15))
                                await self._check_roster(client, roster)
                            elif action=='participants':
                                result=await self._check_roster(client, roster)
                            elif action=='speak':
                                if self.muted:
                                    raise MeetingCommandRejected('Unmute the agent before speaking.')
                                self.state='speaking'
                                reply=check_result(await asyncio.wait_for(client.call_tool('speak_text',{'text':payload}),60))
                                response_text=' '.join(str(getattr(part,'text','')) for part in (getattr(reply,'content',None) or []))
                                interrupted=response_text.startswith('Interrupted by detected speech')
                                result={'submitted':True} if not interrupted else {'submitted':False,'interrupted':True}
                            elif action in {'mute','unmute'}:
                                tool='mute_yourself' if action=='mute' else 'unmute_yourself'
                                check_result(await asyncio.wait_for(client.call_tool(tool,{}),15))
                                self.muted=action=='mute'; result={'muted':self.muted}
                            elif action=='chat':
                                check_result(await asyncio.wait_for(client.call_tool('send_chat_message',{'message':payload}),15))
                                result={'submitted':True}
                            else:
                                raise MeetingCommandRejected('Unsupported command')
                            if not active.done(): active.set_result(result)
                        except asyncio.CancelledError:
                            if not active.done(): active.set_exception(RuntimeError('Meeting ended.'))
                            raise
                        except MeetingCommandRejected:
                            if not active.done(): active.set_exception(RuntimeError('Meeting command failed; check the local engine and meeting.'))
                        except Exception:
                            # A timeout, transport or decoding error does not establish
                            # whether a side effect ran. Never replay it or
                            # execute the next queued action on an uncertain session.
                            if not self.error:
                                self.error='Meeting connection lost or command outcome uncertain. Participation stopped; verify the actual call.'
                            self.state='disconnecting'
                            if not active.done(): active.set_exception(RuntimeError(self.error))
                            raise
                        finally:
                            if self.state != 'disconnecting': self.state='connected'
                            active=None
                            self.active_command=None
                finally:
                    if join_attempted:
                        self.state='disconnecting'
                        try:
                            check_result(await asyncio.wait_for(client.call_tool('leave_meeting',{}),10))
                        except Exception:
                            self.leave_unconfirmed=True
                            self.error='Departure could not be confirmed. Verify the bot is gone, stop the meeting engine and restart OpenPresence.'
                            self.state='error'
        except asyncio.CancelledError:
            raise
        except ImportError:
            self.error='Install the optional meeting dependencies first.'; self.state='error'
        except Exception:
            if not self.error: self.error='Joinly could not connect or join. Start the local meeting engine and check host admission.'
            self.state='error'
        finally:
            self.active_command=None
            self.muted=False; self.name=None
            if self.state=='disconnecting':
                self.state='error' if self.error else 'idle'
                if self.state=='idle':self.provider=None
            if active and not active.done(): active.set_exception(RuntimeError('Meeting ended.'))
            while self.queue and not self.queue.empty():
                _,_,future=self.queue.get_nowait()
                if not future.done(): future.set_exception(RuntimeError('Meeting ended.'))

    async def command(self,action,payload=None):
        if self.state not in {'connected','speaking'} or not self.task or self.task.done():
            raise ValueError('No active meeting connection.')
        if action=='speak' and self.muted:
            raise ValueError('Agent is muted. Unmute before speaking.')
        future=asyncio.get_running_loop().create_future()
        try: self.queue.put_nowait((action,payload,future))
        except asyncio.QueueFull: raise ValueError('Meeting is busy. Try again shortly.') from None
        try:
            return await asyncio.wait_for(future,75)
        except (asyncio.CancelledError, TimeoutError):
            # Queued cancellations are skipped above. An active command may
            # already be executing remotely: cancel it by leaving the call.
            if self.active_command is future:
                await self.stop()
            raise

    async def stop(self):
        async with self.lock:
            if self.task and not self.task.done():
                if self.state!='disconnecting':
                    self.state='disconnecting'; self.task.cancel()
                # The requesting HTTP/GUI task can disappear while departure is
                # pending. It must not send a second cancellation into cleanup.
                try: await asyncio.shield(self.task)
                except asyncio.CancelledError:
                    if not self.task.done():raise
            self.task=None; self.muted=False; self.name=None
            if self.leave_unconfirmed:
                self.state='error'
            else:
                self.state='idle'; self.provider=None; self.error=None
        return self.status()
