"""Single trusted local Joinly MCP session. No external tools or automatic speech."""
import asyncio
import json
import re
import secrets
from collections import Counter
from urllib.parse import unquote, urlsplit

MCP_URL = 'http://127.0.0.1:8000/mcp/'
ROSTER_INTERVAL = 5
MAX_PARTICIPANTS = 200
ADMISSION_INTERVAL = 2
ADMISSION_TIMEOUT = 60
VISIBILITY_TIMEOUT = 60
CONTROLLER_TIMEOUT = 90
# Explicit limits enforced by Joinly v0.5.4's web chat controllers.
CHAT_LIMITS = {'Google Meet': 500, 'Zoom': 1024}


def meeting_provider(url: str, *, browser_only: bool = False) -> str:
    """Allow direct invitation paths. Joinly supports fewer hosts than a normal browser."""
    provider, supported = _invitation(url)
    if not (supported or browser_only):
        raise ValueError(f'Joinly cannot open this {provider} domain. Join in your browser and use the presenter if everyone agrees.')
    return provider


def _invitation(url: str) -> tuple[str, bool]:
    try:
        u = urlsplit(url)
        host = u.hostname or ''
        if (u.scheme != 'https' or u.netloc.lower() not in {host, host + ':443'}
                or len(url) > 4000 or not url.isprintable() or '#' in url
                or any(c.isspace() for c in url) or '\\' in url):
            raise ValueError
        if host == 'meet.google.com' and re.fullmatch(r'/[a-z]{3}-[a-z]{4}-[a-z]{3}/?',u.path):
            return 'Google Meet', True
        zoom = re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)?zoom\.(us|com)', host)
        if zoom:
            if re.fullmatch(r'/(?:j/[0-9]+|wc/(?:join/[0-9]+|[0-9]+(?:/join)?)|my/[A-Za-z0-9_-][A-Za-z0-9_.-]*)/?', u.path):
                return 'Zoom', zoom[1] == 'us'
        if host in {'teams.microsoft.com','teams.live.com','teams.cloud.microsoft'}:
            if re.fullmatch(r'/meet/[0-9]+/?', u.path):
                return 'Microsoft Teams', host != 'teams.cloud.microsoft'
            match = re.fullmatch(r'/l/meetup-join/([^/]+)(?:/([^/]+))?/?', u.path)
            if match and all(re.fullmatch(r'[a-zA-Z0-9_-][a-zA-Z0-9_.:@~-]*', unquote(part))
                             for part in match.groups() if part):
                return 'Microsoft Teams', host != 'teams.cloud.microsoft'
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

    class JoinlyClient(Client):
        async def call_tool(self, name, arguments):
            # Return explicit MCP rejections like the built-in transport. A thrown
            # transport error must never be confused with a waiting-room response.
            return await super().call_tool(name, arguments, raise_on_error=False)

    def local_http(headers=None, timeout=None, auth=None, **_):
        # FastMCP 2.x can enable redirects even when supplied a custom factory.
        # Keep request-level overrides and proxy variables away from meeting data.
        import httpx

        async def local_only(request):
            if request.url != httpx.URL(MCP_URL):
                raise ValueError('Only the trusted local Joinly endpoint is allowed.')

        return httpx.AsyncClient(headers=headers, timeout=timeout or httpx.Timeout(120, connect=5),
                                 auth=auth, trust_env=False, follow_redirects=False,
                                 event_hooks={'request': [local_only]})

    return JoinlyClient(StreamableHttpTransport(
        url=MCP_URL, headers={'joinly-settings': json.dumps({'name': name})},
        httpx_client_factory=local_http))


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



def _participants(result, *, allow_empty=False, google_meet=False):
    """Retain only bounded names and the local-row marker supplied for Meet."""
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
    if not isinstance(payload, list) or len(payload) > MAX_PARTICIPANTS or (not payload and not allow_empty):
        raise ValueError('Unexpected participant list.')
    rows = []
    for participant in payload:
        if not isinstance(participant, dict) or not isinstance(participant.get('name'), str):
            raise ValueError('Unexpected participant list.')
        name = ' '.join(participant['name'].split())
        if not 1 <= len(name) <= 120:
            raise ValueError('Unexpected participant name.')
        # Joinly's Google Meet controller reports "You" separately from the
        # display name. Other fields (mute state, host status) can legitimately
        # change mid-call. Never expose or retain participant email addresses.
        infos = participant.get('infos', []) if google_meet else []
        if not isinstance(infos, list) or any(not isinstance(info, str) for info in infos):
            raise ValueError('Unexpected participant details.')
        rows.append((name, 'You' in infos))
    return rows


def participant_names(result, *, allow_empty=False):
    return [name for name, _ in _participants(result, allow_empty=allow_empty)]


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
        self.visibility_id = None
        self.controller_id = None
        self._expiry = None

    def renew_controller(self, controller_id):
        # Status requests from other tabs must not keep a lost controller alive.
        if not controller_id or controller_id != self.controller_id:
            return
        if self._expiry:
            self._expiry.cancel()
        self._expiry = asyncio.get_running_loop().call_later(
            CONTROLLER_TIMEOUT, self._controller_lost, controller_id)

    def _controller_lost(self, controller_id):
        if (controller_id != self.controller_id or self.state == 'disconnecting'
                or not self.task or self.task.done()):
            return
        self.error = 'Lost the meeting controls. Check that the AI has left the call.'
        self.state = 'disconnecting'
        self.task.cancel()  # _run owns departure, including uncertain outcomes.

    def _clear_controller(self):
        if self._expiry:
            self._expiry.cancel()
            self._expiry = None
        self.controller_id = None

    def status(self):
        status = {'state':self.state,'provider':self.provider,'error':self.error,'muted':self.muted,'leave_unconfirmed':self.leave_unconfirmed}
        if self.state == 'confirming':
            status.update(visibility_id=self.visibility_id, expected_name=self.name + ' (AI)')
        return status

    async def start(self,url,name,consent,passcode=None):
        provider=meeting_provider(url)
        if passcode and provider != 'Zoom':
            raise ValueError('Only Zoom uses a separate meeting passcode here. Clear it and paste the full meeting link.')
        parsed = urlsplit(url)
        url = parsed._replace(netloc=parsed.hostname).geturl()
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
            self.controller_id = secrets.token_hex(16)
            self.renew_controller(self.controller_id)
        return {**self.status(), 'controller_id': self.controller_id}

    async def _check_roster(self, client, expected=None):
        """Detect reported changes. Display names cannot establish identity or consent."""
        try:
            reply = await asyncio.wait_for(client.call_tool('get_participants', {}), 5)
            rows = _participants(check_result(reply), allow_empty=expected is None,
                                 google_meet=self.provider == 'Google Meet')
        except Exception as exc:
            if expected is None and isinstance(exc, MeetingCommandRejected):
                return []
            self.error = 'Could not verify the participant list. Check the call and confirm consent again before rejoining.'
            raise RuntimeError(self.error) from None
        if expected is not None and Counter(rows) != expected:
            self.error = 'The participant list changed. Confirm everyone’s consent again before rejoining.'
            raise RuntimeError(self.error)
        return rows

    async def _admit(self, client, name):
        # Joinly also returns join success in a lobby. Retry only the read-only
        # participant tool before establishing the first nonempty roster.
        self.state = 'waiting'
        try:
            async with asyncio.timeout(ADMISSION_TIMEOUT):
                while True:
                    rows = await self._check_roster(client)
                    if any(is_self and display != name for display, is_self in rows):
                        self.error = 'Google Meet reported the AI under a different name. Verify the visible AI label before rejoining.'
                        raise RuntimeError(self.error)
                    if any(display != name for display, _ in rows):
                        break
                    await asyncio.sleep(ADMISSION_INTERVAL)
        except TimeoutError:
            self.error = 'Could not confirm meeting admission. Check the lobby and participant permissions before retrying.'
            raise

        roster = Counter(rows)
        if sum(display == name for display, _ in rows) != 1:
            # Some providers omit the local participant. Require the host to
            # check the disclosure in the actual call, bound to this session.
            self._visibility_requested = asyncio.Event()
            self._visibility_finished = asyncio.Event()
            self.visibility_id = secrets.token_hex(16)
            self.state = 'confirming'
            try:
                async with asyncio.timeout(VISIBILITY_TIMEOUT):
                    while not self._visibility_requested.is_set():
                        try:
                            async with asyncio.timeout(ROSTER_INTERVAL):
                                await self._visibility_requested.wait()
                        except TimeoutError:
                            await self._check_roster(client, roster)
                    await self._check_roster(client, roster)
            except TimeoutError:
                self.error = 'No confirmation that the AI label was visible. Check the participant list before rejoining.'
                raise
            finally:
                self.visibility_id = None
                self._visibility_finished.set()
        self.state = 'connected'
        return roster

    async def confirm_visible(self, visibility_id, consent):
        if consent is not True:
            raise ValueError('Confirm that the AI is visible and everyone has agreed.')
        if (self.state != 'confirming' or not visibility_id or visibility_id != self.visibility_id
                or self._visibility_requested.is_set()):
            raise ValueError('This meeting is not waiting for your confirmation.')
        task = self.task
        self._visibility_requested.set()
        await self._visibility_finished.wait()
        if self.task is not task or self.state not in {'connected', 'speaking'}:
            raise RuntimeError('The meeting ended or changed. Confirmation discarded.')
        return self.status()

    async def _speak(self, client, text, roster):
        # The speech tool can occupy a full minute. Permit only read-only
        # roster checks concurrently on the same MCP session. Drain cancellation
        # before issuing leave so a failed check never starts another turn.
        speech = asyncio.create_task(client.call_tool('speak_text', {'text': text}))
        try:
            async with asyncio.timeout(60):
                while True:
                    done, _ = await asyncio.wait({speech}, timeout=ROSTER_INTERVAL)
                    if done:
                        return check_result(speech.result())
                    await self._check_roster(client, roster)
        finally:
            if not speech.done():
                speech.cancel()
            await asyncio.gather(speech, return_exceptions=True)

    async def _run(self,url,name,passcode):
        join_attempted=False
        active=None
        try:
            async with self.factory(name) as client:
                try:
                    join_attempted=True
                    check_result(await asyncio.wait_for(client.call_tool('join_meeting',{'meeting_url':url,'participant_name':name,'passcode':passcode}),120))
                    roster = await self._admit(client, name)
                    while True:
                        # Commands are serialized. Long speech also polls the roster.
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
                                result=[name for name, _ in await self._check_roster(client, roster)]
                            elif action=='speak':
                                if self.muted:
                                    raise MeetingCommandRejected('Unmute the agent before speaking.')
                                self.state='speaking'
                                reply=await self._speak(client, payload, roster)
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
            self._clear_controller()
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
        if action == 'chat':
            if not isinstance(payload, str) or not payload.strip():
                raise ValueError('Enter a chat message first.')
            limit = CHAT_LIMITS.get(self.provider)
            if limit and len(payload) > limit:
                raise ValueError(f'Shorten the {self.provider} chat message to {limit} characters and review it again.')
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

    async def stop(self, controller_id=None):
        async with self.lock:
            if controller_id is not None and controller_id != self.controller_id:
                raise ValueError('This call has already ended.')
            self._clear_controller()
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
