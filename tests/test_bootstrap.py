from pathlib import Path
from scripts.ensure_core import ensure_core


def test_reinstalls_when_core_requirements_change(tmp_path):
    req=tmp_path/'requirements.txt';req.write_text('fastapi\n')
    marker=tmp_path/'core.ready';marker.write_text('') # older launchers used empty marker
    calls=[]
    def install(path):calls.append(path.read_text())
    ensure_core(req,marker,install,lambda:True)
    ensure_core(req,marker,install,lambda:True)
    assert calls==['fastapi\n']
    req.write_text('fastapi\ncryptography\n')
    ensure_core(req,marker,install,lambda:True)
    assert calls[-1]=='fastapi\ncryptography\n' and len(calls)==2


def test_failure_does_not_mark_new_requirements_ready(tmp_path):
    req=tmp_path/'requirements.txt';req.write_text('fastapi\n');marker=tmp_path/'core.ready'
    import pytest
    def fail(path):raise RuntimeError('offline')
    with pytest.raises(RuntimeError):ensure_core(req,marker,fail,lambda:True)
    assert not marker.exists()
    calls=[]
    ensure_core(req,marker,lambda p:calls.append(p),lambda:True)
    assert len(calls)==1
    ensure_core(req,marker,lambda p:calls.append(p),lambda:False)
    assert len(calls)==2
