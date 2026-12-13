import ctypes
from ctypes import wintypes
import sys
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from openpresence.desktop_controls import DesktopControls, WindowsHotkey


def test_tray_never_hides_without_a_visible_recovery_control():
    window = Mock()
    controls = DesktopControls(window)
    controls.hide()
    window.hide.assert_not_called()
    controls.icon = Mock(visible=False)
    controls.hide()
    window.hide.assert_not_called()
    controls.icon.visible = True
    controls.hide()
    window.hide.assert_called_once()
    controls.show()
    window.show.assert_called_once()
    window.restore.assert_called_once()
    controls.quit()
    window.destroy.assert_called_once()
    controls.stop()
    controls.show()
    controls.hide()
    controls.quit()
    window.show.assert_called_once()
    window.hide.assert_called_once()
    window.destroy.assert_called_once()
    controls.icon.stop.assert_called_once()


def test_missing_tray_does_not_hide_window_or_enable_a_shortcut(monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'win32')
    window = Mock()
    controls = DesktopControls(window)
    tray = SimpleNamespace(MenuItem=Mock(side_effect=RuntimeError('unavailable')))
    # Use installed Pillow if present; failures still preserve the visible host.
    controls.start(tray_module=tray)
    assert controls.icon is None and controls.hotkey is None
    controls.hide()
    window.hide.assert_not_called()


@pytest.mark.skipif(sys.platform != 'win32', reason='actual Windows message queue')
def test_real_windows_hotkey_registration_dispatch_conflict_and_cleanup():
    fired = threading.Event()
    hotkey = WindowsHotkey(fired.set)
    duplicate = WindowsHotkey(lambda: None)
    try:
        if not hotkey.start():pytest.skip('Ctrl+Alt+O already owned by another application')
        assert not duplicate.start()
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.PostThreadMessageW.restype = wintypes.BOOL
        assert user32.PostThreadMessageW(hotkey.thread_id, hotkey.WM_HOTKEY, hotkey.ID, 0)
        assert fired.wait(2)
    finally:
        duplicate.stop()
        hotkey.stop()
    assert not hotkey.thread.is_alive() and not hotkey.registered
    replacement = WindowsHotkey(lambda: None)
    try:assert replacement.start()
    finally:replacement.stop()
