"""Streaming inference adapters. No implicit provider fallback."""
import json
import os
from urllib.parse import urlsplit
import httpx


def validate_endpoint(endpoint: str) -> str:
    u = urlsplit(endpoint.rstrip('/'))
    if u.scheme not in {'http', 'https'} or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError('Enter an HTTP(S) endpoint without credentials, query or fragment.')
    if u.hostname not in {'localhost', '127.0.0.1', '::1'}:
        if os.getenv('OPENPRESENCE_ALLOW_REMOTE') != '1':
            raise ValueError('Remote endpoints require OPENPRESENCE_ALLOW_REMOTE=1 at startup.')
        if u.scheme != 'https':
            raise ValueError('Remote endpoints must use HTTPS; use a local SSH tunnel for HTTP servers.')
    return endpoint.rstrip('/')


async def stream_answer(provider, endpoint, model, messages, key=None):
    endpoint = validate_endpoint(endpoint)
    headers = {'Accept': 'application/json'}
    if key:
        headers['Authorization'] = f'Bearer {key}'
    payload = {'model': model, 'messages': messages, 'stream': True}
    if provider == 'ollama':
        url = endpoint + '/api/chat'
        payload.update({'options': {'num_ctx': 4096}, 'think': False})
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
            async for line in response.aiter_lines():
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
                    yield token
                if provider == 'ollama' and data.get('done') is True:
                    completed = True
                    break
            if not completed:
                raise RuntimeError('Model stream ended before its completion marker.')
