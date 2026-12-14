import hashlib
import io
import sqlite3

import pytest

from openpresence import backup, library, memories, private_store, weight_check


@pytest.fixture
def store(tmp_path, monkeypatch):
    path = tmp_path/'test.db'
    monkeypatch.setenv('OPENPRESENCE_DB', str(path))
    return path


def test_legacy_migration_and_portable_restore(store):
    secret = 'Confidential prototype schedule'
    with library.db() as conn:
        conn.execute("INSERT INTO memories VALUES ('legacy','default',?)", (secret,))
        conn.execute("INSERT INTO conversations(agent_id,messages) VALUES ('default',?)",
                     ('[{"role":"user","content":"private note"},{"role":"assistant","content":"ok"}]',))
    assert memories.read('default')[0]['text'] == secret
    assert library.conversation('default')['messages'][0]['content'] == 'private note'
    password = 'temporary-fixture-password'
    restored = backup.restore_agent(backup.export_agent('default', password), password)['id']
    assert memories.read(restored)[0]['text'] == secret
    assert library.conversation(restored) == library.conversation('default')
    if private_store.WINDOWS:
        with library.db() as conn:
            assert all(isinstance(r[0], bytes) for r in conn.execute(
                'SELECT text FROM memories UNION ALL SELECT messages FROM conversations'))
        assert secret.encode() not in store.read_bytes()
        assert b'private note' not in store.read_bytes()


@pytest.mark.skipif(not private_store.WINDOWS, reason='requires Windows DPAPI')
def test_record_scope_tamper_and_no_plaintext_fallback(store):
    box = private_store.seal('Thursday at two', 'a', 'one')
    assert private_store.unseal(box, 'a', 'one') == 'Thursday at two'
    for agent, key in [('b', 'one'), ('a', 'two'), ('a', '')]:
        with pytest.raises(private_store.LockedData):
            private_store.unseal(box, agent, key)
    with pytest.raises(private_store.LockedData):
        private_store.unseal(box[:-1], 'a', 'one')
    with library.db() as conn:
        memories.insert(conn, 'default', 'hidden')
    with sqlite3.connect(store) as conn:
        conn.execute('UPDATE memories SET text=?', (b'broken',))
    with pytest.raises(private_store.LockedData):
        memories.read('default')


def test_model_progress_never_substitutes_for_verification():
    data = b'x' * (4*1024*1024+1)
    counts = []
    assert not weight_check.verified(io.BytesIO(data), 'bad', progress=counts.append)
    assert counts == [len(data)-1, len(data)]
    assert weight_check.verified(io.BytesIO(data), hashlib.sha256(data).hexdigest())


def test_documents_tasks_and_search_survive_protected_restore(store):
    from openpresence import daily, semantic
    title = 'Orchid confidentiality'
    text = 'Zephyr schedule 🐾' * 58
    task = 'Return prototype to Alexandra'
    with library.db() as conn:
        conn.execute("INSERT INTO documents(id,agent_id,title,body) VALUES('old','default',?,?)",
                     (title, text))
        conn.execute("INSERT INTO tasks(id,agent_id,title,done) VALUES('old','default',?,0)", (task,))
    doc = library.documents('default')[0]
    assert doc['title'] == title and doc['characters'] == len(text)
    assert library.retrieve('default', 'Zephyr')[0]['title'] == title
    assert daily.list_tasks('default')[0]['title'] == task
    candidates, ids, generation = semantic._snapshot('default')
    assert semantic.index_status('default')['total_passages'] == len(candidates) == 2
    semantic._finish_snapshot('default', ids, generation, 'rev', candidates, {0:[1.,0.]})
    password = 'temporary-fixture-password'
    restored = backup.restore_agent(backup.export_agent('default', password), password)['id']
    assert library.documents(restored)[0]['characters'] == len(text)
    assert daily.list_tasks(restored)[0]['title'] == task
    assert semantic.passages(restored)[0]['excerpt'] == text
    daily.update_task('default','old',daily.Task(title='new secret action'),revision=1)
    if private_store.WINDOWS:
        with sqlite3.connect(store) as db:
            for table, field in [('tasks','title'),('documents','title'),('documents','body'),
                                 ('semantic_vectors','vector')]:
                data = db.execute(f'SELECT {field} FROM {table}').fetchall()
                assert data and all(isinstance(r[0], bytes) and len(r[0]) > 32 for r in data)
        for value in (title, text[:10], task, 'new secret action'):
            assert value.encode() not in store.read_bytes()


@pytest.mark.skipif(not private_store.WINDOWS, reason='requires Windows DPAPI')
def test_swapped_document_columns_cannot_decrypt(store):
    library.add_document('default','Private name','Protected document')
    with sqlite3.connect(store) as db:
        db.execute('UPDATE documents SET body=title')
    with pytest.raises(private_store.LockedData):
        library.retrieve('default','protected')
