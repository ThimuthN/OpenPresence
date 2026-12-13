from openpresence.diagnostics import recommend_model, local_resources, read_models


def test_model_recommendation_is_conservative():
    assert recommend_model([{'vram_mib':8192}],16384)=='qwen3:4b'
    assert recommend_model([{'vram_mib':8192}],4096)=='qwen3:1.7b'
    assert recommend_model([],16384)=='qwen3:1.7b'
    assert recommend_model([{'vram_mib':8192}],None)=='qwen3:1.7b'


def test_local_resources_does_not_create_directory(tmp_path):
    path=tmp_path/'missing'/'library.sqlite3'
    resources=local_resources(path)
    assert resources['cpu_threads'] is None or resources['cpu_threads']>0
    assert resources['ram_mib'] is None or resources['ram_mib']>0
    assert resources['data_disk_free_mib'] is not None and resources['data_disk_free_mib']>=0
    assert not path.parent.exists()


def test_model_inventory_validates_shape_and_bounds():
    assert read_models({'models':[{'name':'qwen3:4b'},{'name':'qwen3:4b'},{'name':5},{'name':''}]})==['qwen3:4b']
    assert len(read_models({'models':[{'name':str(i)} for i in range(150)]}))==100
    for bad in [[],{}, {'models':None}, {'models':'bad'}]:
        try:read_models(bad)
        except ValueError:pass
        else:raise AssertionError('Malformed inventory accepted')


def test_inventory_is_local_bounded_and_never_follows_redirects(monkeypatch,tmp_path):
    import asyncio
    import importlib
    import httpx
    from pathlib import Path
    module=importlib.import_module('openpresence.diagnostics')
    monkeypatch.setattr(module,'database_path',lambda:tmp_path/'db.sqlite3')
    monkeypatch.setattr(module,'query_gpus',lambda:[{'name':'fixture GPU','vram_mib':8192}])
    responses=[httpx.Response(302,headers={'Location':'https://example.invalid/models'}),
               httpx.Response(200,content=b'x'*2_000_001),
               httpx.Response(200,json={'models':[{'name':'qwen3:4b'}]})]
    calls=[]
    def handle(request):
        calls.append(str(request.url))
        return responses.pop(0)
    client=httpx.AsyncClient
    def local_client(**kwargs):
        assert kwargs['trust_env'] is False and kwargs['follow_redirects'] is False
        return client(transport=httpx.MockTransport(handle),**kwargs)
    monkeypatch.setattr(module.httpx,'AsyncClient',local_client)
    async def run():
        first=await module.diagnostics(Path('.'))
        second=await module.diagnostics(Path('.'))
        third=await module.diagnostics(Path('.'))
        assert not first['ollama_running'] and not second['ollama_running']
        assert third['ollama_running'] and third['models']==['qwen3:4b']
    asyncio.run(run())
    assert calls==['http://127.0.0.1:11434/api/tags']*3
