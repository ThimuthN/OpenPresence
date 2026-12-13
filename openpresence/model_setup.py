"""Owner-approved downloads through the local Ollama daemon, not a shell."""
import asyncio
import json
from contextlib import aclosing
from urllib.parse import urlsplit
import httpx
from .model_admission import model_admission

PULL_URL = 'http://127.0.0.1:11434/api/pull'
MODELS = {'qwen3:1.7b', 'qwen3:4b', 'nomic-embed-text'}
MAX_EVENT_BYTES = 65536
MAX_STREAM_BYTES = 16_000_000
MAX_DOWNLOAD_SECONDS = 3600


async def pull_model(model):
    with model_admission.claim('download'):
        async with aclosing(_pull_model(model)) as stream:
            async for event in stream:
                yield event


async def _pull_model(model):
    if model not in MODELS:
        raise ValueError('Choose a supported model.')
    url = urlsplit(PULL_URL)
    if (url.scheme != 'http' or url.hostname != '127.0.0.1' or url.username or
            url.password or url.query or url.fragment or url.path != '/api/pull'):
        raise RuntimeError('Model setup requires the local Ollama daemon.')
    try:
        async with asyncio.timeout(MAX_DOWNLOAD_SECONDS), httpx.AsyncClient(
                timeout=httpx.Timeout(180,connect=3),trust_env=False,follow_redirects=False) as client:
            async with client.stream('POST',PULL_URL,json={'model':model,'stream':True}) as response:
                if response.status_code!=200:
                    raise RuntimeError(f'Ollama returned HTTP {response.status_code}. Check the runtime and network connection.')
                pending=bytearray();received=0
                async for chunk in response.aiter_bytes():
                    received+=len(chunk)
                    if received>MAX_STREAM_BYTES:raise RuntimeError('Download progress exceeded its limit. Check Ollama directly.')
                    pending.extend(chunk)
                    while (end:=pending.find(b'\n'))>=0:
                        if end>MAX_EVENT_BYTES:raise RuntimeError('Invalid download progress event.')
                        line=bytes(pending[:end]);del pending[:end+1]
                        if not line.strip():continue
                        event=_event(line)
                        if event.get('done'):
                            yield event;return
                        yield event
                    if len(pending)>MAX_EVENT_BYTES:raise RuntimeError('Invalid download progress event.')
                if pending.strip():
                    event=_event(bytes(pending));yield event
                    if event.get('done'):return
                raise RuntimeError('Download status ended before Ollama confirmed success. Check installed models and retry if needed.')
    except (TimeoutError,httpx.HTTPError):
        raise RuntimeError('Could not reach or follow local Ollama. Check that it is running and has internet access.') from None


def _event(raw):
    try: event=json.loads(raw)
    except (ValueError,UnicodeError):raise RuntimeError('Ollama returned invalid download progress.') from None
    if not isinstance(event,dict) or event.get('error'):
        raise RuntimeError('Ollama could not download this model. Check disk space, connection and daemon logs.')
    status=event.get('status')
    if not isinstance(status,str) or not status.strip():raise RuntimeError('Invalid download status.')
    if status=='success':return {'done':True}
    progress={'status':status[:160]}
    total,completed=event.get('total'),event.get('completed')
    if type(total) is int and type(completed) is int and 0<=completed<=total<=2**50 and total>0:
        progress.update(total=total,completed=completed)
    return progress
