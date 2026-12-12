"""Local capability checks; no installations or external network access."""
import platform
import shutil
import subprocess
import importlib.util
import httpx
from pathlib import Path

async def diagnostics(root: Path):
    gpus=[]
    cmd=shutil.which('nvidia-smi')
    if cmd:
        import asyncio
        def query():
            try:
                r=subprocess.run([cmd,'--query-gpu=name,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5,check=True)
                return [{'name':row.rsplit(',',1)[0].strip(),'vram_mib':int(row.rsplit(',',1)[1])} for row in r.stdout.splitlines() if ',' in row]
            except (OSError,ValueError,subprocess.SubprocessError):return []
        gpus=await asyncio.to_thread(query)
    models=[];ollama=False
    try:
        async with httpx.AsyncClient(timeout=2,trust_env=False) as client:
            response=await client.get('http://127.0.0.1:11434/api/tags');response.raise_for_status()
            models=[str(m.get('name',''))[:200] for m in response.json().get('models',[]) if isinstance(m,dict)][:100];ollama=True
    except (httpx.HTTPError,ValueError,AttributeError,TypeError):pass
    return {'os':platform.system(),'gpus':gpus,'ollama_running':ollama,'models':models,'docker_cli':bool(shutil.which('docker')),'vrm_renderer':(root/'web/vendor/vrm.js').is_file(),'meeting_client':True,'meeting_client_mode':'sdk' if importlib.util.find_spec('fastmcp') is not None else 'builtin-http','recommended_model':'qwen3:4b' if gpus and max(g['vram_mib'] for g in gpus)>=6000 else 'qwen3:1.7b'}
