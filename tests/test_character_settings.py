"""Character-specific voice, style and greeting persistence."""
import importlib

import pytest
from fastapi.testclient import TestClient

from openpresence import backup, library, partner_answer
from openpresence.characters import character_key

module = importlib.import_module('openpresence.app')
PATH = '/api/agents/default/characters/ink'
VOICE = dict(voice_provider='studio', voice='af_heart', mix_voice='af_bella', mix_percent=35, rate=159)
PRESET = dict(personality='Playful. My secret note.', greeting='Meow!', voice=VOICE)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path/'room.db'))
    with TestClient(module.app) as c:
        yield c


def test_private_voice_settings_are_isolated_and_portable(client):
    assert client.put(PATH, json=PRESET).status_code == 403
    client.headers['x-op-token'] = module.TOKEN
    c = client.put(PATH, json=PRESET)
    assert c.status_code == 200
    ink = c.json()['ink']
    assert ink['voice']['mix_percent'] == 35
    assert client.put(PATH[:-3]+'human', json={'personality':'Calm'}).status_code == 200
    profile = dict(name='Nova', avatar='ink-01', personality='Formal', accent='#f1f2f3')
    updated = client.put('/api/agents/default', json=profile).json()
    assert updated['character_settings']['ink'] == ink
    assert updated['voice_settings'] is None
    # No unreviewed free-form personality or greeting in the meeting prompt.
    assert partner_answer.profile('default') == ('Nova', 'playful')
    blob = backup.export_agent('default', 'a test password')
    assert b'Meow!' not in blob
    restored = backup.restore_agent(blob, 'a test password')
    assert restored['character_settings']['ink'] == ink
    assert list(client.delete(PATH).json()) == ['human']
    assert partner_answer.profile('default') == ('Nova', 'formal')
    assert library.agents()[1]['character_settings']['ink'] == ink
    library.delete_agent(restored['id'])
    with library.db() as db:
        assert db.execute('SELECT count(*) FROM agent_characters').fetchone()[0] == 1


def test_unknown_or_malformed_character_never_overwrites_a_profile(client):
    client.headers['x-op-token'] = module.TOKEN
    assert client.put(PATH+'bogus', json=PRESET).status_code == 422
    assert client.put(PATH.replace('default','unknown'), json=PRESET).status_code == 404
    for invalid in [{'personality':'x'*801}, {'greeting':'x'*121}, {'greeting':'x\ny'},
                    {'voice':dict(VOICE, mix_voice='bf_emma')}, {'autoSpeak':True}]:
        assert client.put(PATH, json={**PRESET, **invalid}).status_code == 422
    assert not library.agents()[0].get('character_settings')


@pytest.mark.parametrize(('avatar','expected'), [
    ('ink-02','ink'), ('f1-5201010','human'), ('f1-5122001-12','anime'),
    ('f1-5331002-21','cyber'), ('f1-5130002-31','presenter'),
    ('f1-33110-02','dragon'), ('p1-000000','portrait'), ('miso','miso')
])
def test_wardrobe_keeps_identity(avatar, expected):
    assert character_key(avatar) == expected
