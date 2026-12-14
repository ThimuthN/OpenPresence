import pytest

from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN, BOOTSTRAP_TOKEN
from openpresence import local_voice, kitten_voice, qwen_voice


def test_voice_model_status_is_private_and_passive(monkeypatch):
    monkeypatch.delenv('OPENPRESENCE_QWEN_PRELOAD', raising=False)
    monkeypatch.setattr(qwen_voice, 'warmup', lambda: pytest.fail('Status cannot start a model'))
    path = '/api/speech/design-status'
    with TestClient(app) as client:
        assert client.get(path).status_code == 403
        client.headers.update({'x-op-token': TOKEN})
        for ready in (False, True, False):
            monkeypatch.setattr(qwen_voice, 'ready', lambda: ready)
            response = client.get(path)
            assert response.json() == {'ready': ready}
            assert response.headers['cache-control'] == 'no-store'


@pytest.mark.parametrize('voice', [
    {'voice_provider':'kokoro','voice':'bf_emma','rate':145,'speak':False},
    {'voice_provider':'studio','voice':'bf_isabella','rate':145,'speak':True,
     'mix_voice':'bm_daniel','mix_percent':35},
    {'voice_provider':'kitten','voice':'kt_jasper','rate':165,'speak':True},
])
def test_saved_voice_preferences_are_independent_and_portable(tmp_path,monkeypatch,voice):
    monkeypatch.setenv('OPENPRESENCE_DB',str(tmp_path/'test.sqlite'))
    with TestClient(app) as c:
        c.headers.update({'x-op-token':TOKEN})
        other=c.post('/api/agents',json={'name':'Other','personality':'','avatar':'sage'}).json()['id']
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


def test_voice_api_validates_mixes_and_routes_timed_and_plain_audio(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path / 'test.sqlite'))
    monkeypatch.setattr(local_voice, 'available_voices', lambda: ['af_heart', 'am_puck'])
    calls = []
    def render(*args):
        calls.append(args)
        return b'fixture'
    monkeypatch.setattr(local_voice, 'synthesize', render)
    with TestClient(app) as client:
        client.headers.update({'x-op-token': TOKEN})
        session = client.get('/api/session', headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()
        assert session['studio_voice'] and session['studio_voices'] == ['af_heart', 'am_puck']
        blend = {'voice_provider':'studio', 'voice':'af_heart', 'mix_voice':'am_puck', 'mix_percent':35}
        for timing in (True,False):
            result = client.post('/api/speech', json={**blend, 'text':'Hello', 'timing':timing})
            assert result.content == b'fixture' and 'x-op-visemes' not in result.headers
        for bad in ({'voice_provider':'system'}, {'voice_provider':'kokoro'},
                    {'voice_provider':'kokoro', 'voice':'am_puck', 'mix_voice':None, 'mix_percent':0},
                    {'mix_voice':'bf_emma'}, {'mix_voice':None}, {'mix_voice':'../unknown'},
                    {'mix_percent':-1}, {'mix_percent':101}, {'mix_percent':True}, {'mix_percent':'30'}):
            request = {**blend, **bad}
            assert client.post('/api/speech', json={**request, 'text':'No'}).status_code == 422
            assert client.put('/api/agents/default/voice', json=request).status_code == 422
        assert calls == [('Hello', 165, 'af_heart', 'am_puck', 35)] * 2


def test_kitten_is_optional_and_cannot_mix_or_cross_providers(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path / 'test.sqlite'))
    monkeypatch.setenv('OPENPRESENCE_KITTEN_DIR', str(tmp_path / 'missing'))
    request = {'voice_provider':'kitten', 'voice':'kt_jasper'}
    with TestClient(app) as client:
        client.headers.update({'x-op-token':TOKEN})
        auth = {'x-op-bootstrap':BOOTSTRAP_TOKEN}
        assert client.get('/api/session', headers=auth).json()['kitten_voices'] == []
        assert client.post('/api/speech', json={**request, 'text':'Hello'}).status_code == 503
        for bad in ({'voice':'af_heart'}, {'voice':'kt_unknown'}, {'voice_provider':'studio'},
                    {'voice_provider':'system'}, {'voice_provider':'kokoro'},
                    {'mix_voice':'kt_bella'}, {'mix_voice':'af_heart', 'mix_percent':55}):
            invalid = {**request, **bad}
            assert client.post('/api/speech', json={**invalid, 'text':'No'}).status_code == 422
            assert client.put('/api/agents/default/voice', json=invalid).status_code == 422
        monkeypatch.setattr(kitten_voice, 'available_voices', lambda: ('kt_jasper',))
        monkeypatch.setattr(kitten_voice, 'synthesize', lambda text, rate, voice: voice.encode())
        assert client.get('/api/session', headers=auth).json()['kitten_voices'] == ['kt_jasper']
        for timing in (False, True):
            result = client.post('/api/speech', json={**request, 'text':'Hello', 'timing':timing})
            assert result.content == b'kt_jasper' and 'x-op-visemes' not in result.headers
