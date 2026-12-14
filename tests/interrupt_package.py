"""Optional Windows 4B preview test. Requires psutil, httpx and OP_MEETING_PACKAGE.

Check the real model process across HTTP stream cancellation, including abandoning
a long prompt without consuming any generated text. No live user data is opened.
"""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
from tempfile import TemporaryDirectory
import time

import httpx
import psutil


def exercise(client, proc, key):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            if client.get('health').is_success:
                break
        except httpx.ConnectError:
            pass
        time.sleep(.1)
    else:
        raise RuntimeError('Packaged server did not start.')
    session = client.get('api/session', headers={'x-op-bootstrap':key}).raise_for_status().json()
    assert session['resident_model'] and session['included_model'] == 'Qwen3 4B'
    client.headers['x-op-token'] = session['token']
    while time.monotonic() < deadline:
        if client.get('api/model-status').raise_for_status().json()['state'] == 'ready':
            break
        time.sleep(.2)
    else:
        raise RuntimeError('Local worker not ready.')

    def children():
        return [p for p in psutil.Process(proc.pid).children(recursive=True) if p.name() == 'op-text.exe']

    def ask(message):
        return client.stream('POST', 'api/chat', json={
            'provider':'bundled', 'endpoint':'http://127.0.0.1', 'model':session['included_model'],
            'messages':[{'role':'user', 'content':message}]
        })

    initial = children()
    assert len(initial) == 1
    for count in (5, 0, 2, 0, 1):
        prompt = ('Describe the snowy mountains in a 300 word story.' if count else
                  'Snow mountains. '*210 + 'Write me a long story.')
        with ask(prompt) as response:
            response.raise_for_status()
            if count:
                events = response.iter_lines()
                for _ in range(count):
                    assert 'delta' in json.loads(next(events))
            else:
                time.sleep(.035)
        start = time.perf_counter()
        # A short gap for the disconnect to reach the loopback service.
        time.sleep(.085)
        with ask('Reply with only the single word RIVER.') as reply:
            reply.raise_for_status()
            events = reply.iter_lines()
            first = json.loads(next(events))
            elapsed = time.perf_counter() - start
            data = [first] + [json.loads(line) for line in events]
        assert children() == initial, 'Model process restarted'
        assert 'delta' in first and data[-1].get('done'), data
        answer = ''.join(e.get('delta','') for e in data).strip()
        assert answer in ('RIVER', 'RIVER.'), answer
        print(f'Cancelled after {count} frames. First follow-up text in {elapsed:.3f}s.')


if __name__ == '__main__':
    package = os.environ.get('OP_MEETING_PACKAGE')
    if not package:
        raise SystemExit('Set OP_MEETING_PACKAGE to a trusted Windows preview executable.')
    with TemporaryDirectory() as folder:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        key = secrets.token_urlsafe(32)
        proc = subprocess.Popen([package,'--conversation','--no-browser','--port',str(port)],
            creationflags=subprocess.CREATE_NO_WINDOW,
            env=dict(os.environ, OPENPRESENCE_DB=str(Path(folder)/'test.db'), OPENPRESENCE_BOOTSTRAP=key))
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}/', timeout=45, trust_env=False) as client:
                exercise(client, proc, key)
        finally:
            proc.terminate()
            proc.wait(timeout=15)
