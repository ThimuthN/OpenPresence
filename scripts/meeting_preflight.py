"""Check an invitation locally or wait for the loopback Joinly engine. Never joins."""
import argparse
import asyncio
import getpass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import warnings

import httpx

from openpresence.joinly_http import JoinlyHttpClient
from openpresence.meetings import meeting_provider


GUIDANCE = {
    'Google Meet': 'Ask the organizer about third-party guest access. Meet may deny an AI request automatically.',
    'Microsoft Teams': 'Check anonymous browser access. Joinly cannot enter an email verification code or sign in.',
    'Zoom': 'Check web guest access and the waiting room. A separate meeting passcode may be required. Never supply an account password.',
}
HEALTH = 'http://127.0.0.1:8000/health'


def invitation_report(url):
    """An invitation and its query stay on this machine, outside the report."""
    provider = meeting_provider(url, browser_only=True)
    try:
        meeting_provider(url)
    except ValueError:
        return {'provider': provider, 'joinly_link_supported': False,
                'next_step': 'This domain only supports the presenter path. Join in your own browser.'}
    return {'provider': provider, 'joinly_link_supported': True, 'next_step': GUIDANCE[provider]}


def _invite():
    # Do not accept invitations as CLI arguments, expose them in process lists
    # or echo the input if a terminal cannot hide it.
    if not sys.stdin.isatty():
        return sys.stdin.readline(4003).rstrip('\r\n')
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        return getpass.getpass('Meeting link (hidden): ')


async def _health(client):
    try:
        async with asyncio.timeout(3):
            async with client.stream('GET', HEALTH, headers={'Accept-Encoding': 'identity'}) as response:
                if response.status_code != 200 or response.headers.get('content-encoding', 'identity') != 'identity':
                    return False
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > 4096:
                        return False
                    body.extend(chunk)
                data = json.loads(body)
                return isinstance(data, dict) and data.get('status') == 'healthy'
    except (httpx.HTTPError, TimeoutError, ValueError, RecursionError):
        return False


async def engine_report(wait, verify):
    # Retry only the side-effect-free health endpoint. A failed MCP handshake
    # may already have allocated a browser, so never repeat it automatically.
    async with httpx.AsyncClient(timeout=2, trust_env=False, follow_redirects=False) as client:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + wait
        while not await _health(client):
            if loop.time() >= deadline:
                return {'engine_healthy': False, 'next_step': 'Check Docker Linux containers, port 8000 and Start Meeting Engine.cmd.'}
            await asyncio.sleep(min(2, max(0, deadline - loop.time())))
    result = {'engine_healthy': True}
    if verify:
        try:
            async with asyncio.timeout(100):
                async with JoinlyHttpClient('OpenPresence compatibility check (AI)') as engine:
                    result['contract'] = await engine.inspect_contract()
        except Exception:
            result['contract'] = {'compatible': False, 'error': 'Could not inspect the local engine. Verify the pinned build.'}
    return result


def windows_hypervisor():
    """A stopped Docker daemon alone cannot distinguish a WSL host failure."""
    if sys.platform != 'win32' or not os.environ.get('SystemRoot'):
        return None
    exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result = subprocess.run(
            [str(exe), '-NoProfile', '-NonInteractive', '-Command',
             '(Get-CimInstance Win32_ComputerSystem -ErrorAction Stop).HypervisorPresent'],
            stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=8,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {b'True': True, b'False': False}.get(result.stdout.strip())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--invite', action='store_true', help='Check a link from a hidden prompt or standard input.')
    parser.add_argument('--health', action='store_true', help='Check 127.0.0.1:8000 without initializing a browser.')
    parser.add_argument('--verify', action='store_true', help='Also initialize the local MCP session and inspect tools. May load browser and speech models.')
    parser.add_argument('--wait', type=int, default=0, metavar='SECONDS', help='Wait up to 300 seconds for /health during engine startup.')
    args = parser.parse_args(argv)
    if not 0 <= args.wait <= 300 or (args.wait and not (args.verify or args.health)):
        parser.error('Use --wait with --health or --verify and a value from 0 through 300.')
    report = {'docker_cli_found': bool(shutil.which('docker')), 'admission_checked': False}
    if args.invite:
        try:
            report['invitation'] = invitation_report(_invite().strip())
        except (ValueError, EOFError, getpass.GetPassWarning):
            print(json.dumps({**report, 'error': 'Paste a direct HTTPS Google Meet, Teams or Zoom meeting link.'}))
            return 2
    if args.health or args.verify:
        report.update(asyncio.run(engine_report(args.wait, args.verify)))
        if not report.get('engine_healthy') and windows_hypervisor() is False:
            report['hypervisor_present'] = False
            report['next_step'] = ('Windows reports no running hypervisor. Check WSL 2 startup and '
                                   'Virtual Machine Platform before retrying Docker. See docs/MEETINGS.md.')
    elif not args.invite:
        report['next_step'] = 'Check an invitation with --invite or the local engine with --health.'
    print(json.dumps(report, indent=2))
    return 0 if (report.get('engine_healthy', True)
                 and report.get('contract', {}).get('compatible', True)
                 and report.get('invitation', {}).get('joinly_link_supported', True)) else 1


if __name__ == '__main__':
    raise SystemExit(main())
