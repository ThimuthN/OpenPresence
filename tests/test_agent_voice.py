from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN


def test_saved_voice_preferences_are_independent_and_portable(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB',str(tmp_path/'test.sqlite'))
    with TestClient(app) as c:
        c.headers.update({'x-op-token':TOKEN})
        other=c.post('/api/agents',json={'name':'Other','personality':'','avatar':'sage'}).json()['id']
        voice={'voice_provider':'kokoro','voice':'bf_emma','rate':145,'speak':False}
        r=c.put('/api/agents/default/voice',json=voice)
        assert r.status_code==200 and r.json()==voice
        assert c.get('/api/agents').json()[0]['voice_settings']==voice
        assert c.get('/api/agents').json()[1]['voice_settings'] is None
        assert c.put('/api/agents/default',json={'name':'Renamed','personality':'','avatar':'nova'}).json()['voice_settings']==voice
        assert c.put(f'/api/agents/{other}/voice',json={**voice,'rate':301}).status_code==422
        assert c.put('/api/agents/default/voice',json={**voice,'key':'not a preference'}).status_code==422
        assert c.put('/api/agents/missing/voice',json=voice).status_code==404
        assert c.put('/api/agents/default/voice',json=voice,headers={'x-op-token':'bad'}).status_code==403
        password='private local backup password'
        r=c.post('/api/agents/default/backup',json={'password':password});assert r.status_code==200
        restored=c.post('/api/agents/restore',files={'backup':('agent.opbackup',r.content)},data={'password':password})
        assert restored.status_code==201 and restored.json()['voice_settings']==voice
        assert c.get('/api/agents').json()[-1]['voice_settings']==voice
