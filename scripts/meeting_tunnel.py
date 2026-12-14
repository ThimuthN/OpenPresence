"""Explicitly run a private Joinly session on your own trusted Linux computer."""
import argparse
import asyncio
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from scripts.meeting_preflight import engine_report


PULSE_INTERVAL = 5


def ssh_command(executable, target, port):
    user, _, host = target.partition('@')
    if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}', user)
            or len(host) > 253
            or not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label)
                       for label in host.split('.'))
            or type(port) is not int or not 1 <= port <= 65535):
        raise ValueError('Enter a Linux user@hostname or user@IPv4 address and a valid port.')
    # Ignore aliases, proxies, multiplexers and forwards in SSH configuration.
    # SSH itself handles key authentication and checks the existing host key.
    return [executable, '-F', 'none', '-T', '-a', '-x',
            '-o', 'BatchMode=yes', '-o', 'PreferredAuthentications=publickey',
            '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
            '-o', 'ExitOnForwardFailure=yes', '-o', 'ConnectTimeout=10',
            '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=2',
            '-L', '127.0.0.1:8000:127.0.0.1:8000', '-p', str(port), target,
            '/usr/bin/python3', '-I', '-B', 'openpresence-meeting-host.py']


async def connect(command):
    # Give Ctrl+C to the controller first. Closing the SSH input stream tells
    # the Linux helper to remove its container before the connection closes.
    group = ({'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt'
             else {'start_new_session': True})
    process = await asyncio.create_subprocess_exec(
        *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, **group)
    check = None
    try:
        process.stdin.write(b'.')
        await process.stdin.drain()
        async with asyncio.timeout(60):
            if await process.stdout.readline() != b'OPENPRESENCE_STARTED\n':
                raise RuntimeError('Host did not start the dedicated engine. Check SSH, Docker and the pinned image.')
        check = asyncio.create_task(engine_report(90, False))
        while True:
            process.stdin.write(b'.')
            await process.stdin.drain()
            if check and check.done():
                if not check.result()['engine_healthy']:
                    raise RuntimeError('The forwarded health check failed. Check forwarding and the Linux engine.')
                check = None
                print('Engine health check passed. Admission is untested. Check compatibility in Meetings.')
                print('Leave and confirm the AI is gone before pressing Ctrl+C here.', flush=True)
            try:
                await asyncio.wait_for(process.wait(), PULSE_INTERVAL)
            except TimeoutError:
                continue
            raise RuntimeError('Tunnel closed unexpectedly. Check the provider participant list.')
    finally:
        process.stdin.close()
        if check is not None:
            check.cancel()
            await asyncio.gather(check, return_exceptions=True)
        try:
            await asyncio.wait_for(process.wait(), 25)
        except TimeoutError:
            process.kill()
            await process.wait()
        if process.returncode:
            raise RuntimeError('SSH or host cleanup failed. Check the host key, Linux helper, container and participant list.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', help='Dedicated Linux user@hostname with a previously verified host key')
    parser.add_argument('--port', type=int, default=22, help='SSH port on the Linux host')
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        print('Use an interactive terminal to approve this session.', file=sys.stderr)
        return 2
    executable = (str(Path(os.environ['SystemRoot']) / 'System32/OpenSSH/ssh.exe')
                  if os.name == 'nt' else shutil.which('ssh'))
    if not executable or not Path(executable).is_file():
        print('OpenSSH client unavailable. See docs/MEETINGS.md.', file=sys.stderr)
        return 1
    try:
        command = ssh_command(executable, args.target, args.port)
    except ValueError as exc:
        parser.error(str(exc))
    print(f'This session starts Joinly on {args.target} over SSH.')
    print('If you join, that machine processes the invitation, passcode, names, audio, transcript and replies.')
    print('Its administrator can access them. Only use a host you control and trust.')
    print('Before joining, tell the organizer and everyone present about the visible AI and remote processing.')
    print('Obtain explicit consent. Leave immediately if anyone objects. Do not share this tunnel.')
    try:
        if input(f'Type TRUST {args.target} to approve this session only: ') != 'TRUST ' + args.target:
            return 2
    except (EOFError, KeyboardInterrupt):
        return 2
    try:
        asyncio.run(connect(command))
    except KeyboardInterrupt:
        print('Tunnel closed. Verify departure in the call.')
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        message = str(exc) if isinstance(exc, RuntimeError) else 'Connection failed. Check the host and meeting.'
        print(message, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
