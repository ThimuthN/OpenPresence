"""No external requests or real invitations."""
import asyncio
import io
import json

import httpx
import pytest

from scripts import meeting_preflight as check


@pytest.mark.parametrize('url,expected,status', [
    ('https://meet.google.com/abc-defg-hij', 'Google Meet', 0),
    ('https://teams.microsoft.com/l/meetup-join/19%3ameeting_X%40thread.v2/0', 'Microsoft Teams', 0),
    ('https://us02web.zoom.us/j/123456789', 'Zoom', 0),
    ('https://teams.cloud.microsoft/meet/123', 'Microsoft Teams', 1),
    ('https://zoom.com/j/123', 'Zoom', 1),
    ('https://meet.google.com.invalid/abc-defg-hij', None, 2),
])
def test_invitation_never_logged_or_opened(monkeypatch, capsys, url, expected, status):
    monkeypatch.setattr(check.sys, 'stdin', io.StringIO(url + '?pwd=private-code\n'))
    monkeypatch.setattr(check, 'engine_report', lambda *a: pytest.fail('Network request'))
    assert check.main(['--invite']) == status
    stdout, stderr = capsys.readouterr()
    assert 'private-code' not in stdout + stderr and url not in stdout + stderr
    report = json.loads(stdout)
    assert not report['admission_checked']
    assert report.get('invitation', {}).get('provider') == expected


@pytest.mark.parametrize('status,body,healthy', [
    (200, b'{"status":"healthy"}', True), (200, b'{"wrong":"healthy"}', False),
    (200, b'{"status":"healthy"}' + b' ' * 5000, False),
    (200, b'<html>Unexpected listener</html>', False), (307, b'', False),
])
def test_health_does_not_follow_redirects_or_accept_another_service(status, body, healthy):
    def handler(request):
        assert str(request.url) == check.HEALTH and request.method == 'GET'
        return httpx.Response(status, content=body, headers={'location': 'https://example.invalid'})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            assert await check._health(client) is healthy
    asyncio.run(run())


@pytest.mark.parametrize('running', [True, False, None])
def test_engine_failure_separates_windows_host_diagnostics(running, monkeypatch, capsys):
    async def unavailable(wait, verify):
        return {'engine_healthy': False, 'next_step': 'Check Docker'}
    monkeypatch.setattr(check, 'engine_report', unavailable)
    monkeypatch.setattr(check, 'windows_hypervisor', lambda: running)
    assert check.main(['--health']) == 1
    report = json.loads(capsys.readouterr().out)
    assert ('WSL 2' in report['next_step']) is (running is False)
    assert not report['admission_checked']


def test_only_health_retries_and_verification_is_explicit(monkeypatch):
    attempts = []

    async def health(client):
        attempts.append('health')
        return len(attempts) > 1

    async def no_delay(_):
        pass

    class Probe:
        def __init__(self, name):
            assert '(AI)' in name

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            attempts.append('close')

        async def inspect_contract(self):
            attempts.append('verify')
            raise RuntimeError('private data')

    monkeypatch.setattr(check, '_health', health)
    monkeypatch.setattr(check.asyncio, 'sleep', no_delay)
    monkeypatch.setattr(check, 'JoinlyHttpClient', Probe)
    assert asyncio.run(check.engine_report(5, False)) == {'engine_healthy': True}
    assert attempts == ['health', 'health']
    result = asyncio.run(check.engine_report(5, True))
    assert result['contract']['compatible'] is False
    assert attempts == ['health', 'health', 'health', 'verify', 'close']
    assert 'private data' not in str(result)
