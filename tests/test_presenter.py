"""The controller alone may confirm a visible identity or validate a room link."""
import importlib
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

module = importlib.import_module('openpresence.app')


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENPRESENCE_DB', str(tmp_path / 'temporary.db'))
    with TestClient(module.app) as c:
        yield c


def test_visibility_requires_a_session_and_explicit_consent(client, monkeypatch):
    url = '/api/meetings/confirm-visible'
    headers = {'X-OP-Token': module.TOKEN}
    payload = {'visibility_id': 'a' * 32, 'consent': True}
    confirm = AsyncMock(return_value={'state': 'connected'})
    monkeypatch.setattr(module.meeting, 'confirm_visible', confirm)
    assert client.post(url, json=payload).status_code == 403
    for bad in [{'visibility_id': ''}, {'consent': 'true'}, {'key': 'unexpected'}]:
        assert client.post(url, headers=headers, json={**payload, **bad}).status_code == 422
    confirm.assert_not_called()
    assert client.post(url, headers=headers, json=payload).json() == {'state': 'connected'}
    confirm.assert_awaited_once_with('a' * 32, True)
    confirm.side_effect = ValueError('Stale session')
    assert client.post(url, headers=headers, json=payload).status_code == 409


@pytest.mark.parametrize(('url', 'expected'), [
    ('https://meet.google.com/abc-defg-hij?authuser=0', 'Google Meet'),
    ('https://teams.cloud.microsoft/meet/123456789?p=private', 'Microsoft Teams'),
    ('https://us02web.zoom.com/j/1222333?pwd=private', 'Zoom'),
    ('https://zoom.us.example.com/j/123', None),
    ('javascript:alert(0)', None),
    ('https://user:secret@teams.microsoft.com/meet/123456', None)
])
def test_link_validation_is_private_and_separate_from_join(client, monkeypatch, url, expected):
    start = AsyncMock()
    monkeypatch.setattr(module.meeting, 'start', start)
    path = '/api/meetings/presentation-link'
    assert client.post(path, json={'url': url}).status_code == 403
    reply = client.post(path, headers={'X-OP-Token': module.TOKEN}, json={'url': url})
    if expected:
        assert reply.json() == {'provider': expected}
    else:
        assert reply.status_code == 400
    assert 'private' not in reply.text and 'secret' not in reply.text
    start.assert_not_called()


def test_native_stage_has_no_session_or_arbitrary_navigation():
    from run import CharacterWindowHost
    from unittest.mock import Mock
    native = Mock()
    native.create_window.return_value = object()
    host = CharacterWindowHost(native, 'http://127.0.0.1:9981/#op=desktop-secret')
    with pytest.raises(ValueError):
        host.open_stage('https://example.com/')
    native.create_window.assert_not_called()
    host.open_stage('e' * 32)
    assert native.create_window.call_args.args[1] == 'http://127.0.0.1:9981/assets/stage.html#' + 'e' * 32
    assert host.close_character('d' * 32) == {'closed': False}
    assert host.close_character('e' * 32) == {'closed': True}
