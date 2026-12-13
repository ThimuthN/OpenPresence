"""Agent inference presets must be independent, non-secret and local by default."""
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN
from openpresence import library


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path/'engine.sqlite'))
    monkeypatch.delenv('OPENPRESENCE_ALLOW_REMOTE', raising=False)
    with TestClient(app) as c:
        c.headers.update({'x-op-token': TOKEN})
        yield c


def preset(**kw):
    return {'provider':'ollama','endpoint':'http://127.0.0.1:11434/',
            'model':'qwen3:1.7b','knowledge_mode':'semantic',**kw}


def test_preset_isolation_and_cascade(client):
    other=client.post('/api/agents',json={'name':'Other','personality':''}).json()['id']
    assert client.put('/api/agents/default/engine',json=preset()).status_code==200
    assert client.put(f'/api/agents/{other}/engine',json=preset(model='qwen3:4b',knowledge_mode='keyword')).status_code==200
    agents={a['id']:a for a in client.get('/api/agents').json()}
    assert agents['default']['engine_settings']==preset(endpoint='http://127.0.0.1:11434')
    assert agents[other]['engine_settings']['model']=='qwen3:4b'
    assert client.put('/api/agents/unknown/engine',json=preset()).status_code==404
    assert client.put('/api/agents/default/engine',json=preset(),headers={'x-op-token':'bad'}).status_code==403
    assert client.delete(f'/api/agents/{other}').status_code==200
    with library.db() as c:
        assert c.execute('SELECT count(*) FROM agent_engine WHERE agent_id=?',(other,)).fetchone()[0]==0


def test_preset_validation(client, monkeypatch):
    path='/api/agents/default/engine'
    assert client.put(path,json=preset(key='never-store-this')).status_code==422
    assert client.put(path,json=preset(model='   ')).status_code==422
    for endpoint in ('http://localhost:invalid','http://localhost:0','http://user:secret@localhost',
                     'http://localhost?key=secret','http://localhost/#secret','http://localhost\\evil',
                     'https://example.org/v1'):
        assert client.put(path,json=preset(endpoint=endpoint)).status_code==400,endpoint
    monkeypatch.setenv('OPENPRESENCE_ALLOW_REMOTE','1')
    assert client.put(path,json=preset(endpoint='http://example.org/v1')).status_code==400
    assert client.put(path,json=preset(provider='compatible',endpoint='https://example.org/v1')).status_code==200


def test_preset_excluded_from_portable_backup(client):
    assert client.put('/api/agents/default/engine',json=preset()).status_code==200
    password='a sufficiently long local password'
    backup=client.post('/api/agents/default/backup',json={'password':password})
    assert backup.status_code==200,backup.text[:200]
    restored=client.post('/api/agents/restore',files={'backup':('agent.opbackup',backup.content)},data={'password':password})
    assert restored.status_code==201,restored.text[:200]
    agents={a['id']:a for a in client.get('/api/agents').json()}
    assert agents['default']['engine_settings']['model']=='qwen3:1.7b'
    assert agents[restored.json()['id']]['engine_settings'] is None
