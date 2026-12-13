"""Opt-in no-join compatibility check against an actual local Joinly server."""
import json
import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient


def run():
    with tempfile.TemporaryDirectory(prefix='op-meeting-smoke-') as tmp:
        os.environ['OPENPRESENCE_DB']=str(Path(tmp)/'test.sqlite')
        os.environ.pop('OPENPRESENCE_ALLOW_REMOTE',None)
        from openpresence.app import app, TOKEN
        with TestClient(app) as client:
            headers={'x-op-token':TOKEN}
            health=client.get('/api/meetings/health',headers=headers)
            if health.status_code!=200 or not health.json().get('engine_healthy'):
                raise RuntimeError('Local Joinly health check did not pass.')
            response=client.post('/api/meetings/preflight',headers=headers,json={'consent':True})
            if response.status_code!=200:
                raise RuntimeError('Engine compatibility request failed: '+response.text[:300])
            report=response.json()
            print(json.dumps(report,indent=2))
            if not report.get('compatible'):
                raise RuntimeError('Advertised Joinly contract differs from our adapter.')
            state=client.get('/api/meetings/status',headers=headers).json()
            if state['state']!='idle':
                raise RuntimeError('Compatibility check did not leave the app idle.')


if __name__=='__main__':
    run()
