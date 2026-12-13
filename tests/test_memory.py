from openpresence.app import BOOTSTRAP_TOKEN
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB',str(tmp_path/'local.sqlite'))
    with TestClient(app) as c:
        c.headers.update({'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']})
        yield c

def test_explicit_conversation_save_restore_and_delete(client):
    url='/api/agents/default/conversation'
    assert client.get(url).json()['messages']==[]
    messages=[{'role':'user','content':'Private note'},{'role':'assistant','content':'Understood'}]
    assert client.put(url,json={'messages':messages}).status_code==200
    assert client.get(url).json()['messages']==messages
    other=client.post('/api/agents',json={'name':'Other','personality':'','avatar':'nova','accent':'#a9f5c2'}).json()['id']
    assert client.get(f'/api/agents/{other}/conversation').json()['messages']==[]
    assert client.delete(url).status_code==200
    assert client.get(url).json()['messages']==[]

def test_conversation_validation_and_auth(client):
    url='/api/agents/default/conversation'
    assert client.put(url,json={'messages':[{'role':'assistant','content':'first'}]}).status_code==400
    assert client.put(url,json={'messages':[{'role':'user','content':'q'}]}).status_code==400
    assert client.put(url,json={'messages':[{'role':'system','content':'bad'}]}).status_code==422
    assert client.get('/api/agents/no-agent/conversation').status_code==404
    assert client.get(url,headers={'x-op-token':'bad'}).status_code==403

def test_speech_rate_validation(client):
    assert client.post('/api/speech',json={'text':'hello','rate':99}).status_code==422
    assert client.post('/api/speech',json={'text':'hello','rate':301}).status_code==422
