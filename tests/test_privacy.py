import sqlite3
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN
from openpresence import library

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path/'privacy.sqlite'))
    with TestClient(app) as c:
        c.headers.update({'x-op-token':TOKEN})
        yield c

PASSWORD='a sufficiently long local password'
MESSAGES=[{'role':'user','content':'private question'},{'role':'assistant','content':'private reply'}]


def test_restore_v1_backup_from_cryptography_46(client):
    from pathlib import Path
    # Synthetic public fixture exported with 46.0.5 before the security upgrade.
    import base64
    blob=base64.b64decode((Path(__file__).parent/'fixtures/backup-v1-crypto46.b64').read_text(encoding='ascii'))
    result=client.post('/api/agents/restore',files={'backup':('legacy.opbackup',blob)},
                       data={'password':'public legacy fixture password'})
    assert result.status_code==201, result.text
    restored=result.json()
    assert restored['id']!='default'
    assert restored['name']=='Legacy fixture' and restored['avatar']=='sage'

def test_retention_expiry_and_scope(client):
    base='/api/agents/default'
    assert client.get(base+'/privacy').json()['chat_retention_days']==0
    other=client.post('/api/agents',json={'name':'Other','personality':''}).json()['id']
    for agent in ('default',other):
        assert client.put(f'/api/agents/{agent}/conversation',json={'messages':MESSAGES}).status_code==200
    with sqlite3.connect(library.database_path()) as c:
        c.execute("UPDATE conversations SET updated=datetime('now','-8 days')")
    assert client.put(base+'/privacy',json={'chat_retention_days':7}).status_code==200
    assert client.get(base+'/conversation').json()['messages']==[]
    assert client.get(f'/api/agents/{other}/conversation').json()['messages']==MESSAGES
    assert client.put(base+'/privacy',json={'chat_retention_days':-1}).status_code==422


def test_encrypted_backup_roundtrip_and_tamper(client):
    base='/api/agents/default'
    assert client.put(base,json={'name':'Sage','personality':'Concise','avatar':'sage','accent':'#93a7d5'}).status_code==200
    assert client.post(base+'/documents',json={'title':'Secret','body':'Secret knowledge 123'}).status_code==201
    assert client.put(base+'/conversation',json={'messages':MESSAGES}).status_code==200
    assert client.put(base+'/privacy',json={'chat_retention_days':30}).status_code==200
    r=client.post(base+'/backup',json={'password':PASSWORD});assert r.status_code==200,r.text[:200]
    blob=r.content
    assert b'Secret knowledge' not in blob and b'private question' not in blob
    assert client.post(base+'/backup',json={'password':'short'}).status_code==422
    def restore(data,password):
        return client.post('/api/agents/restore',files={'backup':('agent.opbackup',data)},data={'password':password})
    assert restore(blob,'wrong but long password').status_code==400
    assert restore(blob[:-1]+bytes([blob[-1]^1]),PASSWORD).status_code==400
    assert len(client.get('/api/agents').json())==1
    r=restore(blob,PASSWORD);assert r.status_code==201,r.text
    other=r.json()['id']; assert other!='default'
    assert next(a for a in client.get('/api/agents').json() if a['id']==other)['avatar']=='sage'
    assert client.get(f'/api/agents/{other}/privacy').json()['chat_retention_days']==30
    assert client.get(f'/api/agents/{other}/conversation').json()['messages']==MESSAGES
    assert library.retrieve(other,'secret knowledge')[0]['excerpt']=='Secret knowledge 123'
    assert client.get(f'/api/agents/{other}/semantic-index').json()['cached_passages']==0
    assert client.post(base+'/backup',json={'password':PASSWORD},headers={'x-op-token':'bad'}).status_code==403


def test_clear_agent_data_keeps_profile_and_other_agents(client):
    base='/api/agents/default'
    other=client.post('/api/agents',json={'name':'Other','personality':''}).json()['id']
    for agent in ('default',other):
        assert client.post(f'/api/agents/{agent}/documents',json={'title':'Secret','body':'keep or erase'}).status_code==201
        assert client.put(f'/api/agents/{agent}/conversation',json={'messages':MESSAGES}).status_code==200
    assert client.post(base+'/erase',json={'confirm':False}).status_code==400
    assert client.post(base+'/erase',json={'confirm':True}).status_code==200
    assert client.get(base+'/documents').json()==[]
    assert client.get(base+'/conversation').json()['messages']==[]
    assert len(client.get('/api/agents').json())==2
    assert len(client.get(f'/api/agents/{other}/documents').json())==1


def test_restore_rejects_unauthenticated_and_oversized_before_parsing(client):
    from openpresence.backup import MAX_BYTES
    url='/api/agents/restore'
    assert client.post(url,headers={'x-op-token':'bad'},content=b'not multipart').status_code==403
    assert client.post(url,headers={'content-length':str(MAX_BYTES+65537)},content=b'not multipart').status_code==413
    assert client.post(url,headers={'content-length':'invalid'},content=b'not multipart').status_code==411
