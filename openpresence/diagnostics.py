"""Local capability checks; no installations or external network access."""
import asyncio
import ctypes
import importlib.util
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

import httpx

from .library import database_path

MIB = 1024 * 1024


def total_ram_mib():
    try:
        if os.name == 'nt':
            class MemoryStatus(ctypes.Structure):
                _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in ('total_phys', 'avail_phys', 'total_page',
                    'avail_page', 'total_virtual', 'avail_virtual', 'avail_extended')]
            status = MemoryStatus()
            status.length = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.total_phys // MIB or None
            return None
        size = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
        return size // MIB if size > 0 else None
    except (AttributeError, OSError, ValueError):
        return None


def local_resources(path):
    """Report the data volume, not the potentially different Ollama model volume."""
    free = None
    try:
        folder = Path(path).absolute().parent
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
        free = shutil.disk_usage(folder).free // MIB
    except OSError:
        pass
    return {'cpu_threads': os.cpu_count(), 'ram_mib': total_ram_mib(), 'data_disk_free_mib': free}


def recommend_model(gpus, ram_mib):
    """A conservative starting point, not a fit guarantee or measured benchmark."""
    return 'qwen3:4b' if ram_mib is not None and ram_mib >= 8192 and any(
        g['vram_mib'] >= 6000 for g in gpus) else 'qwen3:1.7b'


def read_models(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get('models'), list):
        raise ValueError('Invalid model inventory.')
    names = []
    for model in payload['models']:
        name = model.get('name') if isinstance(model, dict) else None
        if isinstance(name, str) and 0 < len(name) <= 200 and name.strip() == name and name not in names:
            names.append(name)
        if len(names) == 100:
            break
    return names


def query_gpus():
    cmd = shutil.which('nvidia-smi')
    if not cmd:
        return []
    try:
        result = subprocess.run([cmd, '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'],
                                capture_output=True, text=True, timeout=5, check=True)
        gpus = []
        for row in result.stdout.splitlines()[:32]:
            name, sep, memory = row.rpartition(',')
            if sep:
                try:
                    mib = int(memory)
                except ValueError:
                    continue
                if mib > 0:
                    gpus.append({'name': name.strip()[:200], 'vram_mib': mib})
        return gpus
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


async def diagnostics(root: Path):
    resources, gpus = await asyncio.gather(asyncio.to_thread(local_resources, database_path()),
                                           asyncio.to_thread(query_gpus))
    models = []
    ollama = False
    try:
        async with asyncio.timeout(4), httpx.AsyncClient(timeout=2, trust_env=False, follow_redirects=False) as client:
            async with client.stream('GET', 'http://127.0.0.1:11434/api/tags') as response:
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > 2_000_000:
                        raise ValueError('Inventory too large.')
                models = read_models(json.loads(data))
                ollama = True
    except (TimeoutError, httpx.HTTPError, ValueError, TypeError):
        pass
    return {'os': platform.system(), 'gpus': gpus, **resources, 'ollama_running': ollama, 'models': models,
            'docker_cli': bool(shutil.which('docker')), 'vrm_renderer': (root/'web/vendor/vrm.js').is_file(),
            'meeting_client': True, 'meeting_client_mode': 'sdk' if importlib.util.find_spec('fastmcp') is not None else 'builtin-http',
            'recommended_model': recommend_model(gpus, resources['ram_mib'])}
