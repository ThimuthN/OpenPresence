"""Private meeting brief: bounded local generation, no storage or meeting actions."""
import asyncio
import importlib
import json
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

appmod = importlib.import_module('openpresence.app')


class Session:
    def __init__(self, transcript='Alex: We agreed to review the report on Friday.'):
        self.task = NS(done=lambda: False)
        self.state = 'connected'
        self.transcript = transcript
        self.command = AsyncMock(return_value=transcript)

    async def stop(self):
        pass


def test_brief_local_snapshot(monkeypatch):
    session = Session()
    monkeypatch.setattr(appmod, 'meeting', session)
    calls = []

    async def answer(provider, endpoint, model, messages, key):
        calls.append((provider, endpoint, model, messages, key))
        yield 'Decision: Review the report on Friday. [1]'

    monkeypatch.setattr(appmod, 'stream_answer', answer)
    with TestClient(appmod.app) as client:
        headers = {'x-op-token': appmod.TOKEN}
        assert client.post('/api/meetings/brief', json={}).status_code == 403
        assert client.post('/api/meetings/brief', headers=headers, json={}).status_code == 400
        result = client.post('/api/meetings/brief', headers=headers, json={'consent': True})
        assert result.status_code == 200, result.text
        assert result.json() == {'text': 'Decision: Review the report on Friday. [1]', 'transcript': session.transcript}
    assert session.command.await_count == 1
    session.command.assert_awaited_with('transcript')
    assert calls[0][-1] is None
    messages = calls[0][3]
    assert session.transcript not in messages[0]['content']
    assert json.loads(messages[1]['content'])['transcript'] == '[1] '+session.transcript


def test_brief_rejects_external_empty_and_stale(monkeypatch):
    session = Session('')
    monkeypatch.setattr(appmod, 'meeting', session)
    monkeypatch.setenv('OPENPRESENCE_ALLOW_REMOTE', '1')
    calls = []

    async def answer(*args):
        calls.append(args)
        session.task = NS(done=lambda: False)
        yield 'Stale output'

    monkeypatch.setattr(appmod, 'stream_answer', answer)
    with TestClient(appmod.app) as client:
        headers = {'x-op-token': appmod.TOKEN}
        def brief(**kw):
            return client.post('/api/meetings/brief', headers=headers, json={'consent':True, **kw})
        assert brief(endpoint='https://example.org/v1').status_code == 400
        assert session.command.await_count == 0
        assert brief().status_code == 409
        assert not calls
        session.command.return_value = 'Alex: Hello'
        assert brief().status_code == 409
        assert len(calls) == 1


def test_brief_rejects_oversized_output(monkeypatch):
    session = Session()
    monkeypatch.setattr(appmod, 'meeting', session)

    async def answer(*args):
        yield 'x' * 6001

    monkeypatch.setattr(appmod, 'stream_answer', answer)
    with TestClient(appmod.app) as client:
        response = client.post('/api/meetings/brief', headers={'x-op-token':appmod.TOKEN}, json={'consent':True})
        assert response.status_code == 503
        assert 'x' * 100 not in response.text
