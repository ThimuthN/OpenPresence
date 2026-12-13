import pytest
from fastapi.testclient import TestClient

from openpresence import backup, daily, library
from openpresence.app import app, TOKEN


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path / 'local.db'))
    with TestClient(app, headers={'x-op-token':TOKEN}) as c:
        yield c


PATH = '/api/agents/default/tasks'
TASK = {'title':'Test a reminder', 'due':1700000000000}


def test_private_list(client, monkeypatch):
    assert client.get(PATH, headers={'x-op-token':'wrong'}).status_code == 403
    assert client.get('/api/agents/unknown/tasks').status_code == 404
    for data in ({'title':'  '}, {'title':'line\nbreak'}, {**TASK,'due':True}, {**TASK,'done':1},
                 {**TASK,'due':-1}, {'title':'x'*201}, {**TASK,'extra':1}):
        assert client.post(PATH, json=data).status_code == 422
    monkeypatch.setattr(daily, 'MAX_TASKS', 1)
    result = client.post(PATH, json=TASK)
    assert result.status_code == 201
    assert client.post(PATH, json=TASK).status_code == 409
    item = result.json()[0]
    url = PATH + '/' + item['id'] + '?revision=1'
    assert client.put(url, json={**TASK,'done':True}).json()[0]['done'] is True
    assert client.put(url, json=TASK).status_code == 409
    assert client.delete(url).status_code == 409
    assert client.delete(url[:-1]+'2').json() == []


def test_tasks_round_trip_scoped_erase_and_delete(client):
    original = client.post(PATH, json=TASK).json()
    password = 'testing the backup'
    blob = backup.export_agent('default', password)
    assert TASK['title'].encode() not in blob
    aid = backup.restore_agent(blob, password)['id']
    other = '/api/agents/' + aid + '/tasks'
    restored = client.get(other).json()[0]
    assert restored['due'] == TASK['due'] and restored['id'] != original[0]['id']
    assert client.delete(other+'/'+original[0]['id']+'?revision=1').status_code == 409
    library.erase_agent_data('default')
    assert client.get(PATH).json() == []
    assert client.get(other).json() == [restored]
    library.delete_agent(aid)
    with library.db() as conn:
        assert conn.execute('SELECT count(*) FROM tasks').fetchone()[0] == 0
