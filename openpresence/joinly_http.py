"""Limited stateful Streamable HTTP adapter for the trusted local Joinly engine.

This is not a general MCP client. Only OpenPresence's existing meeting commands
are supported. No remote hosts, tools supplied by models, automatic retries of
side effects, server-initiated requests, or resumable SSE sessions.
"""
import asyncio
import json
from types import SimpleNamespace
from urllib.parse import urlsplit

import httpx
from . import __version__

VERSIONS = ('2025-11-25', '2025-06-18', '2025-03-26')
REQUIRED_TOOL_ARGS = {
    'join_meeting': {'meeting_url', 'participant_name', 'passcode'},
    'leave_meeting': set(), 'speak_text': {'text'},
    'send_chat_message': {'message'}, 'mute_yourself': set(),
    'unmute_yourself': set(), 'get_participants': set(),
}
TOOLS = frozenset(REQUIRED_TOOL_ARGS)
MAX_RESPONSE = 3_000_000


class JoinlyHttpClient:
    def __init__(self, name, *, url='http://127.0.0.1:8000/mcp/', transport=None):
        u = urlsplit(url)
        if u.scheme != 'http' or u.hostname != '127.0.0.1' or u.username or u.password or u.query or u.fragment or u.path != '/mcp/':
            raise ValueError('Only the trusted local Joinly endpoint is allowed.')
        self.url = url
        self.name = name
        self.transport = transport
        self.http = None
        self.session = None
        self.protocol = None
        self.sequence = 0

    @property
    def headers(self):
        headers = {'Accept': 'application/json, text/event-stream', 'joinly-settings': json.dumps({'name': self.name})}
        if self.session:
            headers['Mcp-Session-Id'] = self.session
        if self.protocol:
            headers['MCP-Protocol-Version'] = self.protocol
        return headers

    async def __aenter__(self):
        self.http = httpx.AsyncClient(timeout=httpx.Timeout(120, connect=5), trust_env=False, follow_redirects=False, transport=self.transport)
        try:
            result = await asyncio.wait_for(self._request('initialize', {'protocolVersion': VERSIONS[0], 'capabilities': {}, 'clientInfo': {'name': 'OpenPresence', 'version': __version__}}), 60)
            self.protocol = result.get('protocolVersion')
            if self.protocol not in VERSIONS or not self.session:
                raise RuntimeError('Joinly must support a stateful MCP session. Try the optional SDK client.')
            await asyncio.wait_for(self._notification('notifications/initialized'), 5)
            return self
        except BaseException:
            await self.__aexit__(None, None, None)
            raise

    async def __aexit__(self, *_):
        if self.http is None:
            return
        try:
            if self.session:
                # Leave is a separate verified tool command; DELETE is cleanup only.
                try:
                    async with asyncio.timeout(3):
                        async with self.http.stream('DELETE', self.url, headers=self.headers):
                            pass
                except (TimeoutError, httpx.HTTPError):
                    pass
        finally:
            await self.http.aclose()
            self.http = None
            self.session = None
            self.protocol = None

    async def _notification(self, method, params=None):
        message = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            message['params'] = params
        async with self.http.stream('POST', self.url, headers=self.headers, json=message) as response:
            if response.status_code != 202:
                raise RuntimeError('Joinly did not accept the MCP notification.')

    @staticmethod
    def _match(message, request_id):
        if not isinstance(message, dict) or message.get('jsonrpc') != '2.0':
            raise RuntimeError('Unexpected meeting engine response.')
        if 'method' in message:
            if 'id' in message:
                raise RuntimeError('Server-initiated MCP requests are not supported by this adapter.')
            return None  # notifications do not authorize any operation
        if type(message.get('id')) is not int or message['id'] != request_id:
            raise RuntimeError('Meeting engine response ID did not match.')
        if 'error' in message or not isinstance(message.get('result'), dict):
            raise RuntimeError('Meeting engine rejected the MCP request.')
        return message['result']

    async def _result(self, response, request_id):
        mime = response.headers.get('content-type', '').split(';', 1)[0].strip().lower()
        total = 0
        pending = bytearray()
        data_lines = []
        async for chunk in response.aiter_bytes():
            total += len(chunk)
            if total > MAX_RESPONSE:
                raise RuntimeError('Meeting engine response exceeds its limit.')
            pending.extend(chunk)
            if mime == 'text/event-stream':
                while (end := pending.find(b'\n')) >= 0:
                    line = bytes(pending[:end]).rstrip(b'\r')
                    del pending[:end+1]
                    if line.startswith(b'data:'):
                        value = line[5:]
                        data_lines.append(value[1:] if value.startswith(b' ') else value)
                    elif not line:
                        event = b'\n'.join(data_lines)
                        data_lines.clear()
                        if event.strip():
                            result = self._match(json.loads(event), request_id)
                            if result is not None:
                                return result
        if mime == 'application/json':
            result = self._match(json.loads(pending), request_id)
            if result is not None:
                return result
        # No retry/rejoin: a lost response is not evidence that a side effect failed.
        raise RuntimeError('Meeting engine response did not complete. Check the call before retrying.')

    async def _request(self, method, params):
        if self.http is None:
            raise RuntimeError('Meeting engine is not connected.')
        self.sequence += 1
        request_id = self.sequence
        try:
            async with self.http.stream('POST', self.url, headers=self.headers, json={'jsonrpc': '2.0', 'id': request_id, 'method': method, 'params': params}) as response:
                if response.status_code != 200:
                    raise RuntimeError('Meeting engine returned an HTTP error. Check the local session.')
                if method == 'initialize':
                    session = response.headers.get('Mcp-Session-Id', '')
                    if session and (len(session) > 512 or any(not 0x21 <= ord(c) <= 0x7e for c in session)):
                        raise RuntimeError('Invalid local session identifier.')
                    self.session = session or None
                return await self._result(response, request_id)
        except asyncio.CancelledError:
            if self.session and self.protocol:
                try:
                    await asyncio.wait_for(self._notification('notifications/cancelled', {'requestId': request_id, 'reason': 'Local request stopped'}), 2)
                except (TimeoutError, RuntimeError, httpx.HTTPError):
                    pass
            raise

    async def _list(self, method, field):
        """Bounded discovery; never invoke a tool returned by the engine."""
        params = {}
        seen = set()
        entries = []
        for _ in range(5):
            page = await asyncio.wait_for(self._request(method, params), 10)
            items = page.get(field)
            if not isinstance(items, list) or len(entries) + len(items) > 256:
                raise RuntimeError('Invalid or oversized meeting capability list.')
            entries.extend(items)
            cursor = page.get('nextCursor')
            if cursor is None:
                return entries
            if not isinstance(cursor, str) or not cursor or len(cursor)>1024 or cursor in seen:
                raise RuntimeError('Invalid meeting capability cursor.')
            seen.add(cursor)
            params = {'cursor':cursor}
        raise RuntimeError('Meeting capability list exceeded its page limit.')

    async def inspect_contract(self):
        """Check advertised schemas only; no invitation, call or transcript data."""
        tools = await self._list('tools/list', 'tools')
        resources = await self._list('resources/list', 'resources')
        known = {}
        for tool in tools:
            if not isinstance(tool, dict) or not isinstance(tool.get('name'), str):
                raise RuntimeError('Invalid advertised meeting tool.')
            name = tool['name']
            if name in REQUIRED_TOOL_ARGS:
                if name in known:
                    raise RuntimeError('Duplicate advertised meeting tool.')
                known[name] = tool.get('inputSchema')
        missing = sorted(TOOLS - known.keys())
        incompatible = []
        for name, schema in known.items():
            properties = schema.get('properties', {}) if isinstance(schema,dict) else None
            required = schema.get('required', []) if isinstance(schema,dict) else None
            if (not isinstance(properties,dict) or not isinstance(required,list)
                    or any(not isinstance(x,str) for x in required)
                    or schema.get('type') != 'object'
                    or not REQUIRED_TOOL_ARGS[name] <= properties.keys()
                    or not set(required) <= REQUIRED_TOOL_ARGS[name]):
                incompatible.append(name)
        transcript = any(isinstance(r,dict) and r.get('uri')=='transcript://live' for r in resources)
        return {'compatible':not missing and not incompatible and transcript,
                'protocol':self.protocol,'missing_tools':missing,
                'incompatible_tools':sorted(incompatible),'transcript_resource':transcript}

    async def call_tool(self, name, args):
        if name not in TOOLS:
            raise ValueError('Unsupported meeting tool.')
        result = await self._request('tools/call', {'name': name, 'arguments': args})
        content = result.get('content')
        is_error = result.get('isError', False)
        if not isinstance(content, list) or not isinstance(is_error, bool):
            raise RuntimeError('Unexpected meeting tool result.')
        return SimpleNamespace(is_error=is_error, structured_content=result.get('structuredContent'), content=[SimpleNamespace(text=x['text']) for x in content if isinstance(x, dict) and x.get('type') == 'text' and isinstance(x.get('text'), str)])

    async def read_resource(self, uri):
        if uri != 'transcript://live':
            raise ValueError('Unsupported meeting resource.')
        result = await self._request('resources/read', {'uri': uri})
        contents = result.get('contents', [])
        if not isinstance(contents, list):
            raise RuntimeError('Unexpected transcript content.')
        return [SimpleNamespace(text=x['text']) for x in contents if isinstance(x, dict) and x.get('uri') == uri and isinstance(x.get('text'), str)]
