"""Optional local receipt for previously verified local model weights on Windows.

The interpreter, model store and receipt must be in the same trusted installation.
This is an unchanged-file check, never a replacement for verifying a download.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def _identity(stream):
    if os.name != 'nt':
        return None
    import ctypes
    from ctypes import wintypes
    import msvcrt

    class BasicInfo(ctypes.Structure):
        _fields_ = [(key, ctypes.c_longlong) for key in ('created', 'access', 'written', 'changed')] + [
            ('attributes', wintypes.DWORD)
        ]

    class FileId(ctypes.Structure):
        _fields_ = [('volume', ctypes.c_ulonglong), ('identifier', ctypes.c_ubyte * 16)]

    kernel = ctypes.WinDLL('kernel32')
    handle = wintypes.HANDLE(msvcrt.get_osfhandle(stream.fileno()))
    fs = ctypes.create_unicode_buffer(32)
    if not kernel.GetVolumeInformationByHandleW(handle, None, 0, None, None, None, fs, len(fs)):
        return None
    info = BasicInfo()
    if fs.value != 'NTFS' or not kernel.GetFileInformationByHandleEx(
        handle, 0, ctypes.byref(info), ctypes.sizeof(info)
    ):
        return None
    # Query FileIdInfo directly. Python 3.11 and 3.13 disagree on the width
    # of st_dev on this platform, invalidating receipts between interpreters.
    file_id = FileId()
    if not kernel.GetFileInformationByHandleEx(handle, 18, ctypes.byref(file_id), ctypes.sizeof(file_id)):
        return None
    inode = int.from_bytes(file_id.identifier, 'little')
    if not (inode and info.changed and info.written):
        return None
    return [file_id.volume, inode, os.fstat(stream.fileno()).st_size, info.created, info.written, info.changed]


def _record(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
        os.replace(temp, path)
    except OSError:
        # Read-only installations can always run with full verification.
        if temp:
            temp.unlink(missing_ok=True)


def verified(stream, expected, cancelled=None, *, receipts=None, progress=None):
    """Read every byte unless this exact installed weight file has a matching receipt."""
    identity = _identity(stream) if receipts else None
    if identity:
        path = receipts / ('.verified-' + expected + '.json')
        record = json.dumps([expected, *identity]).encode()
        try:
            if not path.is_symlink() and path.is_file() and path.stat().st_size == len(record):
                if path.read_bytes() == record:
                    return True
        except OSError:
            pass
    digest = hashlib.sha256()
    processed = 0
    while chunk := stream.read(4 * 1024 * 1024):
        if cancelled is not None and cancelled.is_set():
            return False
        digest.update(chunk)
        if progress:
            processed += len(chunk)
            progress(processed)
    if digest.hexdigest() != expected:
        return False
    if identity:
        if _identity(stream) != identity:
            return False
        _record(path, record)
    return True
