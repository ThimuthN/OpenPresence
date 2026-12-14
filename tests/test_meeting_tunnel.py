"""No SSH connection, keys or calls. Real Linux container requires explicit opt-in."""
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts import meeting_host as host
from scripts import meeting_tunnel as tunnel


@pytest.mark.parametrize('target', [
    '-oProxyCommand=bad', 'guest@host -L *:9999', 'a@user@example.org',
    'ssh://user@host:22', 'user@host;command', 'bob@other/../../x',
    'guest@host\n', 'guest@-invalid.example', 'host', 'guest@localhost:2022',
])
def test_invalid_targets_cannot_supply_options_or_commands(target):
    with pytest.raises(ValueError):
        tunnel.ssh_command('ssh', target, 22)


@pytest.mark.parametrize('port', [-1, 0, 65536, '22'])
def test_invalid_port_rejected(port):
    with pytest.raises(ValueError):
        tunnel.ssh_command('ssh', 'user@example.invalid', port)


def test_effective_ssh_configuration_is_local_only():
    ssh = shutil.which('ssh')
    if not ssh:
        pytest.skip('OpenSSH client not installed')
    argv = tunnel.ssh_command(ssh, 'guest@joinly.invalid', 2222)
    # -G prints effective settings without connecting. Ignore all machine config.
    assert argv[1:3] == ['-F', 'none']
    result = subprocess.run([ssh, '-G', *argv[1:]], stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, timeout=5, check=True)
    settings = result.stdout.lower().splitlines()
    assert 'hostname joinly.invalid' in settings and 'port 2222' in settings
    assert 'batchmode yes' in settings and 'exitonforwardfailure yes' in settings
    assert 'preferredauthentications publickey' in settings
    assert 'stricthostkeychecking true' in settings or 'stricthostkeychecking yes' in settings
    assert 'forwardagent no' in settings and 'forwardx11 no' in settings
    assert [s.replace('[', '').replace(']', '') for s in settings if s.startswith('localforward ')] == [
        'localforward 127.0.0.1:8000 127.0.0.1:8000']
    assert not any(s.startswith(('remoteforward ', 'dynamicforward ', 'proxycommand ')) for s in settings)


@pytest.mark.parametrize('tty,reply', [(False, ''), (True, ''), (True, 'yes')])
def test_no_launch_without_explicit_interactive_approval(monkeypatch, tty, reply):
    monkeypatch.setattr(sys.stdin, 'isatty', lambda: tty)
    monkeypatch.setattr('builtins.input', lambda _: reply)
    monkeypatch.setattr(tunnel, 'connect', lambda *_: pytest.fail('Unexpected SSH launch'))
    assert tunnel.main(['guest@example.invalid']) != 0


CONTAINER = 'b' * 64


def test_host_launch_and_heartbeat_loss_stop_only_our_container():
    calls = []

    def docker(*args):
        calls.append(args)
        return {'version': 'linux 28.4.1', 'create': CONTAINER, 'start': CONTAINER,
                'inspect': 'true', 'rm': CONTAINER}[args[0]]

    pulses = iter([True, True, False])
    host.serve(docker, lambda: next(pulses))
    assert calls[1][0] == 'create'
    assert '127.0.0.1:8000:8000' in calls[1]
    assert '--pull=never' in calls[1] and host.IMAGE in calls[1]
    assert calls[2] == ('start', CONTAINER)
    assert calls[-1] == ('rm', '--force', CONTAINER)
    launcher = Path(__file__).resolve().parents[1] / 'Start Meeting Engine.cmd'
    assert host.IMAGE in launcher.read_text(encoding='utf-8')


@pytest.mark.parametrize('version', ['linux 27.5.1', 'windows 29.2.1', '', 'linux unknown'])
def test_host_requires_linux_and_safe_localhost_publishing(version):
    def docker(*args):
        assert args[0] == 'version'
        return version
    with pytest.raises(RuntimeError):
        host.serve(docker, lambda: True)


def test_host_refuses_to_remove_an_unverified_container():
    calls = []
    def docker(*args):
        calls.append(args)
        return 'linux 29.2.1' if args[0] == 'version' else 'untrusted-container'
    with pytest.raises(RuntimeError):
        host.serve(docker, lambda: True)
    assert [cmd[0] for cmd in calls] == ['version', 'create']


def test_host_start_failure_cleans_up_stopped_container():
    calls = []
    def docker(*args):
        calls.append(args)
        if args[0] == 'start':
            raise RuntimeError('occupied port')
        return 'linux 28.0.0' if args[0] == 'version' else CONTAINER
    with pytest.raises(RuntimeError, match='occupied port'):
        host.serve(docker, lambda: True)
    assert calls[-1] == ('rm', '--force', CONTAINER)


@pytest.mark.parametrize('healthy', [True, False])
def test_controller_closes_host_on_interrupt_or_unhealthy_engine(monkeypatch, tmp_path, healthy):
    # Actual parent and child processes exchanging the SSH stdio protocol.
    # No ssh, shell, port binding, container or provider is involved.
    trace = tmp_path / 'operations'
    program = """
import sys
sys.path.insert(0, sys.argv[1])
from scripts.meeting_host import serve
sys.stdout.reconfigure(newline='\\n')
def docker(*args):
    with open(sys.argv[2], 'a') as trace:
        print(args[0], file=trace)
    return {'version':'linux 28.0.0','create':'b'*64,'start':'','inspect':'true','rm':''}[args[0]]
serve(docker, lambda: sys.stdin.buffer.read(1) == b'.')
"""
    command = [sys.executable, '-I', '-B', '-c', program, str(Path(host.__file__).resolve().parents[1]), str(trace)]
    monkeypatch.setattr(tunnel, 'PULSE_INTERVAL', .03)

    async def run():
        checked = asyncio.Event()
        async def health(wait, verify):
            assert not verify
            checked.set()
            return {'engine_healthy': healthy}
        monkeypatch.setattr(tunnel, 'engine_report', health)
        task = asyncio.create_task(tunnel.connect(command))
        try:
            await asyncio.wait_for(checked.wait(), 8)
            if healthy:
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                with pytest.raises(RuntimeError, match='health check failed'):
                    await asyncio.wait_for(task, 5)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    asyncio.run(run())
    calls = trace.read_text().splitlines()
    assert calls[:3] == ['version', 'create', 'start']
    assert 'inspect' in calls and calls[-1] == 'rm'


@pytest.mark.skipif(os.environ.get('OPENPRESENCE_REQUIRE_MEETING_HOST') != '1',
                    reason='Requires a dedicated Linux Docker runner and the pinned local image')
def test_linux_docker_host_publishes_only_loopback_and_removes_container():
    """Use the real host process and Docker. Simulate only SSH stdio and EOF."""
    assert sys.platform == 'linux'
    assert os.environ.get('JOINLY_IMAGE', host.IMAGE) == host.IMAGE

    def docker(*args):
        return subprocess.check_output(['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
                                        *args], text=True, timeout=10).strip()

    async def run():
        process = await asyncio.create_subprocess_exec(
            sys.executable, '-I', '-B', str(Path(host.__file__).resolve()),
            env={'SSH_CONNECTION': '127.0.0.1 40001 127.0.0.1 22'},
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
        try:
            process.stdin.write(b'.')
            await process.stdin.drain()
            assert await asyncio.wait_for(process.stdout.readline(), 60) == b'OPENPRESENCE_STARTED\n'
            ports = docker('inspect', '--format', '{{json .NetworkSettings.Ports}}', 'openpresence-meetings')
            assert {p: links for p, links in json.loads(ports).items() if links} == {
                '8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '8000'}]}
            assert docker('inspect', '--format', '{{.Config.Image}}', 'openpresence-meetings') == host.IMAGE
            check = asyncio.create_task(tunnel.engine_report(120, False))
            while not check.done():
                process.stdin.write(b'.')
                await process.stdin.drain()
                await asyncio.wait({check}, timeout=tunnel.PULSE_INTERVAL)
            assert (await check)['engine_healthy']
        finally:
            process.stdin.close()
            assert await asyncio.wait_for(process.wait(), 25) == 0
    asyncio.run(run())
    assert not docker('ps', '-aq', '--filter', 'name=^/openpresence-meetings$')
