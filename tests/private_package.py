"""Windows preview smoke test with isolated user data, no real mic or chat history."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time

import httpx


def check_launch(package, db, first):
    key = secrets.token_urlsafe(32)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    start = time.monotonic()
    env = dict(os.environ, OPENPRESENCE_DB=str(db), OPENPRESENCE_BOOTSTRAP=key)
    proc = subprocess.Popen([package, '--conversation', '--no-browser', '--port', str(port)],
                            creationflags=subprocess.CREATE_NO_WINDOW, env=env)
    try:
        with httpx.Client(base_url=f'http://127.0.0.1:{port}/', trust_env=False, timeout=45) as client:
            while proc.poll() is None and time.monotonic()-start < 90:
                try:
                    if client.get('health').is_success:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(.1)
            else:
                raise RuntimeError('Package did not start.')
            session = client.get('api/session', headers={'x-op-bootstrap':key}).raise_for_status().json()
            assert session['protected_memory'] and session['resident_model']
            client.headers['x-op-token'] = session['token']
            while time.monotonic()-start < 120:
                if client.get('api/model-status').raise_for_status().json()['state'] == 'ready':
                    break
                time.sleep(.1)
            else:
                raise RuntimeError('Model did not become ready.')
            print(f'Process to ready {time.monotonic()-start:.2f}s', flush=True)
            base = 'api/agents/default/'
            title, body, task = 'Fixture Nightingale', 'Confidential sample data only', 'Review private fixture'
            if first:
                client.post(base+'documents', json={'title':title,'body':body}).raise_for_status()
                client.post(base+'tasks', json={'title':task}).raise_for_status()
            assert client.get(base+'documents').raise_for_status().json()[0]['title'] == title
            assert client.get(base+'tasks').raise_for_status().json()[0]['title'] == task
            assert all(value.encode() not in db.read_bytes() for value in (title, body, task))
            print('Protected document and task verified', flush=True)
    finally:
        proc.terminate()
        proc.wait(timeout=15)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder)/'isolated.db'
        for index in range(3):
            check_launch(os.environ['OP_MEETING_PACKAGE'], db, index == 0)
