"""Linux side of the optional Joinly tunnel. Standard library only.

Install this file as ~/openpresence-meeting-host.py on a trusted machine.
The Windows helper supplies no shell commands or meeting data over stdin.
"""
import os
import re
import select
import signal
import subprocess
import sys
import tempfile


IMAGE = 'ghcr.io/joinly-ai/joinly@sha256:d19ca294eb24625d69d8069d0168cb5214af3652fbf721eb07480177eb4b9ea0'
PULSE_TIMEOUT = 30


def serve(docker, pulse):
    if not pulse():
        raise RuntimeError('No controller.')
    # Older Docker releases could expose even localhost-published ports to
    # machines on the same network segment. Never run a public MCP server.
    version = docker('version', '--format', '{{.Server.Os}} {{.Server.Version}}')
    match = re.fullmatch(r'linux (\d+)\.\d+\.\d+(?:[-+][a-zA-Z0-9.+~-]+)?', version)
    if not match or int(match[1]) < 28:
        raise RuntimeError('Requires Linux Docker Engine 28 or newer.')
    # Create first. We must have the exact ID before starting any browser.
    container = docker('create', '--pull=never', '--name', 'openpresence-meetings',
                       '--log-driver=none', '-p', '127.0.0.1:8000:8000',
                       IMAGE, '--stt', 'whisper', '--tts', 'kokoro')
    if not re.fullmatch('[0-9a-f]{64}', container):
        raise RuntimeError('Invalid container ID.')
    try:
        docker('start', container)
        print('OPENPRESENCE_STARTED', flush=True)
        while pulse():
            if docker('inspect', '--format', '{{.State.Running}}', container) != 'true':
                raise RuntimeError('Joinly exited.')
    finally:
        # Never stop another process by name after a collision or failed start.
        docker('rm', '--force', container)


def _pulse():
    # One-way heartbeat from the helper. EOF, invalid input or a lost client
    # all end the session, even if SSH has not yet noticed a network failure.
    if not select.select([sys.stdin], [], [], PULSE_TIMEOUT)[0]:
        return False
    data = os.read(sys.stdin.fileno(), 64)
    return bool(data) and data == b'.' * len(data)


def main():
    if sys.platform != 'linux' or not os.getenv('SSH_CONNECTION') or sys.stdin.isatty():
        sys.exit('Run the meeting tunnel client against a trusted Linux SSH host.')
    # Let EOF or timeout trigger cleanup on an SSH hangup.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    with tempfile.TemporaryDirectory(prefix='openpresence-joinly-') as home:
        def docker(*args):
            # Always target the local Unix socket. Never follow a Docker context,
            # access registry credentials or pass the login environment to Joinly.
            command = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock', *args]
            result = subprocess.run(command, env={'PATH': '/usr/bin:/bin', 'HOME': home},
                                    stdin=subprocess.DEVNULL, capture_output=True,
                                    check=True, timeout=15, text=True)
            return result.stdout.strip()
        try:
            serve(docker, _pulse)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            sys.exit('Host unavailable or cleanup failed. Verify the dedicated Linux engine.')


if __name__ == '__main__':
    main()
