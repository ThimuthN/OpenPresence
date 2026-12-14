"""Protect personal facts and saved chats with the current Windows user's DPAPI."""
import ctypes
import sys

WINDOWS = sys.platform == 'win32'
_PREFIX = b'OP-DPAPI-1\x00'


class LockedData(RuntimeError):
    """Do not expose sensitive inputs or OS internals in an error response."""


class _Blob(ctypes.Structure):
    _fields_ = [('size', ctypes.c_uint32), ('data', ctypes.c_void_p)]


def _protect(value: bytes, scope: bytes, decrypt: bool) -> bytes:
    # Buffers must stay alive until the native call returns. No machine-wide
    # scope, optional UI or application-managed key material.
    content = ctypes.create_string_buffer(value)
    entropy = ctypes.create_string_buffer(scope)
    source = _Blob(len(value), ctypes.addressof(content))
    extra = _Blob(len(scope), ctypes.addressof(entropy))
    target = _Blob()
    api = ctypes.windll.crypt32
    transform = api.CryptUnprotectData if decrypt else api.CryptProtectData
    no_ui = 1
    if not transform(ctypes.byref(source), None, ctypes.byref(extra), None, None,
                     no_ui, ctypes.byref(target)):
        raise LockedData('Windows could not unlock or protect personal data.')
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(target.data))


def _scope(agent_id, key):
    # Fact IDs are generated UUIDs. An empty key means saved conversation.
    return f'OpenPresence/v1/{agent_id}/{key}'.encode()


def seal(text, agent_id, key=''):
    if not WINDOWS:
        return text
    return _PREFIX + _protect(text.encode(), _scope(agent_id, key), False)


def unseal(value, agent_id, key=''):
    if isinstance(value, str) and not WINDOWS:
        return value
    if not WINDOWS or not isinstance(value, bytes) or not value.startswith(_PREFIX):
        raise LockedData('Open the original Windows profile and export an encrypted backup.')
    return _protect(value[len(_PREFIX):], _scope(agent_id, key), True).decode()


def migrate(conn):
    """SQLite TEXT is legacy data. Binary values are never treated as plaintext."""
    if not WINDOWS:
        return
    for key, owner, text in conn.execute(
            "SELECT id,agent_id,text FROM memories WHERE typeof(text)='text'").fetchall():
        conn.execute('UPDATE memories SET text=? WHERE id=?', (seal(text, owner, key), key))
    for owner, text in conn.execute(
            "SELECT agent_id,messages FROM conversations WHERE typeof(messages)='text'").fetchall():
        conn.execute('UPDATE conversations SET messages=? WHERE agent_id=?', (seal(text, owner), owner))
