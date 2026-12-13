"""Actual Windows WebView2/tray smoke; synthetic OS message, no physical keypress.
Requires optional desktop dependencies and an interactive Windows desktop.
"""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import os
import tempfile
import threading
import time

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
temporary = tempfile.TemporaryDirectory(prefix='openpresence-native-smoke-')
os.environ['OPENPRESENCE_DB'] = str(Path(temporary.name) / 'library.sqlite3')
import webview
import uvicorn
from openpresence.app import app, BOOTSTRAP_TOKEN
from openpresence.desktop_controls import DesktopControls
from run import wait_ready

server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=18765, access_log=False, log_level='warning'))
thread = threading.Thread(target=server.run, daemon=True)
thread.start()
assert wait_ready(server, thread)
window = webview.create_window('OpenPresence desktop verification', f'http://127.0.0.1:18765/#op={BOOTSTRAP_TOKEN}', width=1000, height=740)
controls = DesktopControls(window)
failures = []

def verify():
    try:
        for _ in range(100):
            if window.evaluate_js("!!document.querySelector('#stage')"):break
            time.sleep(.1)
        else:raise AssertionError('Actual app UI did not load')
        controls.start(global_shortcut=True)
        for _ in range(40):
            if controls.icon and controls.icon.visible:break
            time.sleep(.1)
        assert controls.icon and controls.icon.visible
        assert controls.hotkey.registered
        controls.hide()
        time.sleep(.2)
        assert not window.native.Visible
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        assert user32.PostThreadMessageW(controls.hotkey.thread_id, controls.hotkey.WM_HOTKEY, controls.hotkey.ID, 0)
        for _ in range(40):
            if window.native.Visible:break
            time.sleep(.1)
        assert window.native.Visible
        print('PASS: actual WebView2 app UI, real tray, hide, global-message show/restore')
    except Exception as exc:
        failures.append(exc)
        print(type(exc).__name__, str(exc))
    finally:
        controls.stop()
        window.destroy()

try: webview.start(verify, gui='edgechromium', debug=False)
finally:
    controls.stop()
    server.should_exit = True
    thread.join(15)
    temporary.cleanup()
assert not failures, failures
assert not controls.hotkey.thread.is_alive()
print('PASS: tray/hotkey/service shutdown; no microphone or meeting involved')
