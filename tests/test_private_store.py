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
