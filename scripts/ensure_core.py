"""Install core dependencies only on first run, a requirements change or damage."""
from pathlib import Path
import hashlib
import importlib.util
import subprocess
import sys


def ensure_core(requirements, marker, install, modules_available):
    fingerprint=hashlib.sha256(requirements.read_bytes()).hexdigest()
    try:ready=marker.read_text().strip()==fingerprint
    except OSError:ready=False
    if ready and modules_available():return False
    print('Installing or repairing OpenPresence core dependencies. Internet may be required.',flush=True)
    install(requirements)
    temporary=marker.with_suffix('.tmp')
    temporary.write_text(fingerprint+'\n')
    temporary.replace(marker)
    return True


def main():
    root=Path(__file__).resolve().parent.parent
    ensure_core(root/'requirements.txt',Path(sys.prefix)/'openpresence-core.ready',
                lambda path:subprocess.run([sys.executable,'-m','pip','install','-r',str(path)],check=True),
                lambda:all(importlib.util.find_spec(m) is not None for m in ('fastapi','uvicorn','httpx','multipart','cryptography')))


if __name__=='__main__':main()
