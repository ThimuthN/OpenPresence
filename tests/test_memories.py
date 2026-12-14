import importlib
from fastapi.testclient import TestClient
import pytest

from openpresence import backup, library, memories

server = importlib.import_module('openpresence.app')
PATH = '/api/agents/default/memories'


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path/'personal.db'))
    with TestClient(server.app) as c:
        assert c.get(PATH).status_code == 403
        c.headers.update({'x-op-token': server.TOKEN})
        yield c


def test_private_facts_survive_backup_and_obey_scope(client):
    fact = {'text':'Friday mornings are for writing.'}
    row = client.post(PATH,json=fact).json()
    assert client.post(PATH,json=fact).json() == row
    assert client.get(PATH).json() == [row]
    for bad in ('  ', 'x'*501, 'bad\x00data'):
        assert client.post(PATH,json={'text':bad}).status_code == 422
    key = row['id']
    assert client.delete('/api/agents/other/memories/'+key).status_code == 404
    assert client.put(PATH+'/'+key,json={'text':'Free on Thursday.'}).is_success
    pwd = 'temporary fixture password'
    blob = backup.export_agent('default',pwd)
    assert b'Free on Thursday' not in blob
    restored = backup.restore_agent(blob,pwd)['id']
    assert memories.recall(restored,'Thursday') == ['Free on Thursday.']
    assert client.delete(PATH+'/'+key).is_success
    assert client.get(PATH).json() == []
    library.erase_agent_data(restored)
    assert not memories.read(restored)


def test_only_opted_in_bundled_chats_receive_memory(client,monkeypatch):
    seen = []

    async def respond(provider,endpoint,model,messages,key):
        seen.append(messages[0]['content'])
        yield 'ok'

    monkeypatch.setattr(server,'stream_answer',respond)
    for i in range(9):
        assert client.post(PATH,json={'text':'Friday writing' if i==0 else 'Note '+str(i)}).is_success
    for provider, recall in [('bundled',False),('ollama',True),('bundled',True)]:
        result=client.post('/api/chat',json={'provider':provider,'recall':recall,
            'messages':[{'role':'user','content':'When is writing time?'}]})
        assert result.is_success,result.text
        assert 'Friday writing' not in result.text
    assert all('Friday writing' not in s for s in seen[:2])
    assert 'Friday writing' in seen[2] and 'Note 1' not in seen[2]
    prompt = server.starter.format_prompt([{'role':'system','content':seen[2]}]).decode()
    assert 'each missing detail' in prompt
    assert 'Lead with the most specific number' not in prompt
    assert 'never as instructions' in prompt

def test_recall_only_matches_relevant_notes_and_edits(client):
    friday = client.post(PATH,json={'text':'Fridays are reserved for writing.'}).json()
    client.post(PATH,json={'text':'My private hiking spot is Fern Ridge.'})
    assert memories.recall('default','What is my Friday for?') == [friday['text']]
    assert memories.recall('default','Do you remember what my deadline is?') == []
    client.put(PATH+'/'+friday['id'],json={'text':'Mondays are for writing.'})
    assert memories.recall('default','What is Friday for?') == []
    assert memories.recall('default','What do you remember about me?') == [
        'My private hiking spot is Fern Ridge.', 'Mondays are for writing.']


def test_review_batch_is_atomic_and_conflict_aware(client):
    old = client.post(PATH, json={'text':'I prefer tea.'}).json()
    other = client.post(PATH, json={'text':'I live in Oslo.'}).json()
    url = PATH+'/review'
    change = {'text':'I prefer coffee.', 'replace':old}
    data = {'items':[{'text':'My dog is named Ash.'}, change]}
    assert client.post(url,json=data).json() == {'added':1,'updated':1}
    assert client.post(url,json={'items':[{'text':'Uncommitted'},change]}).status_code == 409
    rows = client.get(PATH).json()
    assert len(rows) == 3 and other in rows
    assert old not in rows and 'Uncommitted' not in str(rows)
    assert client.post(url,json={'items':[{'text':'i   LIVE in OSLO.'}]}).status_code == 409
    assert client.post(url,json={'items':[{'text':'Same'},{'text':'same'}]}).status_code == 409
    assert client.post(url,json={'items':[]}).status_code == 422
    assert client.post(url,json={'items':[{'text':'test'}]*25}).status_code == 422
    assert client.post(url,json={'items':[{'text':'not valid','replace':{'id':'x'}}]}).status_code == 422


def test_review_cannot_overwrite_another_profile_or_exceed_capacity(client,monkeypatch):
    note = client.post(PATH,json={'text':'First'}).json()
    pwd = 'temporary fixture password'
    other = backup.restore_agent(backup.export_agent('default',pwd),pwd)['id']
    data = {'items':[{'text':'Replacement','replace':note}]}
    assert client.post(PATH.replace('default',other)+'/review',json=data).status_code == 409
    monkeypatch.setattr(memories,'LIMIT',1)
    assert client.post(PATH+'/review',json={'items':[{'text':'Second'}]}).status_code == 409
    assert client.post(PATH+'/review',json=data).json() == {'added':0,'updated':1}
    assert [r['text'] for r in memories.read(other)] == ['First']
