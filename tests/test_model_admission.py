import asyncio
import importlib
import json
from contextlib import aclosing

import pytest
from fastapi.testclient import TestClient
from openpresence import providers, model_setup, semantic
from openpresence.model_admission import model_admission, ModelBusy

appmod = importlib.import_module('openpresence.app')


def test_shared_admission_rejects_competing_work_and_closes_upstream(monkeypatch):
    closed = []
    async def upstream(*args, **kwargs):
        try:
            yield 'first'
            yield 'second'
        finally:
            closed.append(True)
    monkeypatch.setattr(providers, '_stream_answer', upstream)
    async def run():
        async with aclosing(providers.stream_answer('ollama','http://localhost','fixture',[])) as active:
            assert await anext(active) == 'first'
            assert model_admission.status() == {'busy':True,'operation':'response'}
            for competing in [providers.stream_answer('compatible','http://localhost','other',[]), model_setup.pull_model('qwen3:4b')]:
                async with aclosing(competing):
                    with pytest.raises(ModelBusy, match='busy'):
                        await anext(competing)
            with pytest.raises(ModelBusy):
                await semantic.retrieve_semantic('default','question')
        assert closed == [True]
        assert model_admission.status() == {'busy':False,'operation':None}
        assert [x async for x in providers.stream_answer('ollama','http://localhost','fixture',[])] == ['first','second']
    asyncio.run(run())


def test_cancellation_releases_slot_only_after_upstream_finally(monkeypatch):
    async def run():
        started = asyncio.Event()
        closed = asyncio.Event()
        async def upstream(*args, **kwargs):
            try:
                started.set()
                await asyncio.Event().wait()
                yield 'unreachable'
            finally:
                assert model_admission.status()['busy']
                closed.set()
        monkeypatch.setattr(providers, '_stream_answer', upstream)
        async def consume():
            async for _ in providers.stream_answer('ollama','http://localhost','fixture',[]):
                pass
        task = asyncio.create_task(consume())
        await asyncio.wait_for(started.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert closed.is_set()
        assert not model_admission.status()['busy']
    asyncio.run(run())


def test_failure_and_download_close_release_slot(monkeypatch):
    async def broken(*args, **kwargs):
        yield 'part'
        raise RuntimeError('provider failed')
    monkeypatch.setattr(providers, '_stream_answer', broken)
    monkeypatch.setattr(model_setup, '_pull_model', broken)
    async def run():
        with pytest.raises(RuntimeError,match='provider failed'):
            async for _ in providers.stream_answer('ollama','http://localhost','fixture',[]):
                pass
        async with aclosing(model_setup.pull_model('qwen3:4b')) as download:
            assert await anext(download) == 'part'
            assert model_admission.status()['operation']=='download'
            with pytest.raises(ModelBusy):
                await semantic.retrieve_semantic('default','query')
        assert not model_admission.status()['busy']
    asyncio.run(run())


def test_api_busy_errors_are_actionable_and_status_requires_owner(monkeypatch):
    async def diagnostics(*args):
        return {'fixture':True}
    monkeypatch.setattr(appmod,'diagnostics',diagnostics)
    h = {'x-op-token':appmod.TOKEN}
    body = {'messages':[{'role':'user','content':'hello'}]}
    with model_admission.claim('download'), TestClient(appmod.app) as client:
        assert client.get('/api/diagnostics').status_code==403
        assert client.get('/api/diagnostics',headers=h).json()['model_work']=={'busy':True,'operation':'download'}
        response = client.post('/api/chat',headers=h,json=body)
        events = [json.loads(x) for x in response.text.splitlines()]
        assert len(events)==1 and 'busy' in events[0]['error']
        response = client.post('/api/models/benchmark',headers=h,json={'consent':True})
        assert response.status_code==409 and 'busy' in response.json()['detail']
        response = client.post('/api/models/pull',headers=h,json={'consent':True,'model':'qwen3:4b'})
        assert 'busy' in json.loads(response.text)['error']
        response = client.post('/api/chat',headers=h,json={**body,'use_knowledge':True,'knowledge_mode':'semantic'})
        assert response.status_code==409 and 'busy' in response.json()['detail']
    assert not model_admission.status()['busy']


def test_local_followup_waits_only_for_pending_reset(monkeypatch):
    from openpresence import starter

    async def upstream(*args, **kwargs):
        yield 'new'

    monkeypatch.setattr(providers, '_stream_answer', upstream)

    async def run():
        reset = asyncio.get_running_loop().create_future()
        monkeypatch.setattr(starter.resident, 'reset_done', reset, raising=False)
        async with aclosing(providers.stream_answer('bundled', '', '', [])) as reply:
            with model_admission.claim('response'):
                task = asyncio.create_task(anext(reply))
                await asyncio.sleep(0)
                assert not task.done()
                with pytest.raises(ModelBusy):
                    await anext(providers.stream_answer('ollama', '', '', []))
                reset.set_result(None)
            assert await task == 'new'
            with pytest.raises(ModelBusy):
                await anext(providers.stream_answer('bundled', '', '', []))

    asyncio.run(run())
