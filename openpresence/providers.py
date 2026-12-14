"""Streaming inference adapters. No implicit provider fallback."""
import asyncio
from contextlib import aclosing
import json
import os
from urllib.parse import urlsplit
import httpx
from .model_admission import model_admission


def validate_endpoint(endpoint: str) -> str:
    if not endpoint or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in endpoint) or '\\' in endpoint:
        raise ValueError('Endpoint must not contain whitespace, control characters or backslashes.')
    u = urlsplit(endpoint.rstrip('/'))
    if u.port == 0:
        raise ValueError('Endpoint port must be between 1 and 65535.')
    if u.scheme not in {'http', 'https'} or not u.hostname or u.username is not None or u.password is not None or u.query or u.fragment:
        raise ValueError('Enter an HTTP(S) endpoint without credentials, query or fragment.')
    if u.hostname not in {'localhost', '127.0.0.1', '::1'}:
        if os.getenv('OPENPRESENCE_ALLOW_REMOTE') != '1':
            raise ValueError('Remote endpoints require OPENPRESENCE_ALLOW_REMOTE=1 at startup.')
        if u.scheme != 'https':
            raise ValueError('Remote endpoints must use HTTPS; use a local SSH tunnel for HTTP servers.')
    return endpoint.rstrip('/')


MAX_OUTPUT_CHARS = 12000
MAX_STREAM_BYTES = 2_000_000
MAX_STREAM_SECONDS = 120


async def stream_answer(provider, endpoint, model, messages, key=None, *, balance=None):
    try:
        # Only interrupted local work gets a handoff. Never queue behind a
        # live generation, download or remote request.
        if provider == 'bundled':
            from .starter import resident
            reset = resident.reset_done
            if reset is not None and reset.get_loop() is asyncio.get_running_loop():
                await asyncio.shield(reset)
        with model_admission.claim('response'):
            async with asyncio.timeout(MAX_STREAM_SECONDS), aclosing(
                    _stream_answer(provider, endpoint, model, messages, key, balance=balance)) as stream:
                async for token in stream:
                    yield token
    except TimeoutError:
        raise RuntimeError('Model response timed out. Try a smaller model or shorter prompt.') from None


async def _bounded_lines(response):
    pending = bytearray()
    received = 0
    async for chunk in response.aiter_bytes():
        received += len(chunk)
        if received > MAX_STREAM_BYTES:
            raise RuntimeError('Model stream exceeded its byte limit.')
        pending.extend(chunk)
        while (end := pending.find(b'\n')) >= 0:
            line = bytes(pending[:end]); del pending[:end+1]
            yield line.decode('utf-8')
    if pending:
        yield pending.decode('utf-8')


async def _stream_answer(provider, endpoint, model, messages, key=None, *, balance=None):
    endpoint = validate_endpoint(endpoint)
    if provider == 'bundled':
        from . import starter
        if key or endpoint != 'http://127.0.0.1' or model != starter.model_name():
            raise ValueError('Use the included local model without a server or key.')
        if balance:
            from . import balances
            yield balance.summary + ' '
            if balance.plan and balance.total > balance.spent:
                # Never stream an unverified allocation while the rest of the plan
                # is still being generated.
                suggestion = ''
                async with aclosing(starter.stream(balances.plan_request(balance))) as stream:
                    async for token in stream:
                        suggestion += token
                        if len(suggestion) > 180:
                            break
                yield balances.checked_step(suggestion)
            return
        async with aclosing(starter.stream(messages)) as stream:
            async for token in stream:
                yield token
        return
    headers = {'Accept': 'application/json'}
    if key:
        headers['Authorization'] = f'Bearer {key}'
    payload = {'model': model, 'messages': messages, 'stream': True}
    if provider == 'ollama':
        url = endpoint + '/api/chat'
        payload.update({'options': {'num_ctx': 4096, 'num_predict': 600}, 'think': False})
    elif provider == 'compatible':
        url = endpoint + '/chat/completions'
        payload['max_tokens'] = 600
    else:
        raise ValueError('Unknown provider')
    async with httpx.AsyncClient(timeout=httpx.Timeout(90, connect=5), trust_env=False, follow_redirects=False) as client:
        async with client.stream('POST', url, json=payload, headers=headers) as response:
            if response.status_code != 200:
                raise RuntimeError(f'Model server returned HTTP {response.status_code}. Check the model, endpoint and credentials.')
            completed = False
            output = 0
            async for line in _bounded_lines(response):
                if not line.strip():
                    continue
                if provider == 'compatible':
                    if not line.startswith('data:'):
                        continue
                    line = line[5:].strip()
                    if line == '[DONE]':
                        completed = True
                        break
                data = json.loads(line)
                if data.get('error'):
                    raise RuntimeError('The model provider returned an error.')
                if provider == 'ollama':
                    token = data.get('message', {}).get('content', '')
                else:
                    choices = data.get('choices') or []
                    token = choices[0].get('delta', {}).get('content') if choices else ''
                if token:
                    if not isinstance(token, str):
                        raise RuntimeError('Invalid model output.')
                    output += len(token)
                    if output > MAX_OUTPUT_CHARS:
                        raise RuntimeError('Model response exceeded its output limit.')
                    yield token
                if provider == 'ollama' and data.get('done') is True:
                    completed = True
                    break
            if not completed:
                raise RuntimeError('Model stream ended before its completion marker.')
