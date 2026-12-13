"""Optional Windows window controls. No audio, meeting or inference capability."""
import ctypes
from ctypes import wintypes
import sys
import threading


class WindowsHotkey:
    """Own a RegisterHotKey message queue, rather than a keyboard hook."""
    ID = 0x4F50
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012

    def __init__(self, callback):
        self.callback = callback
        self.ready = threading.Event()
        self.stopping = threading.Event()
        self.registered = False
        self.thread_id = None
        self.thread = None

    def start(self):
        if sys.platform != 'win32':return False
        self.thread = threading.Thread(target=self._run, daemon=True, name='openpresence-hotkey')
        self.thread.start()
        if not self.ready.wait(3):
            self.stop()
            return False
        return self.registered

    def _run(self):
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.UnregisterHotKey.restype = wintypes.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.restype = wintypes.BOOL
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD
        self.thread_id = kernel32.GetCurrentThreadId()
        try:
            # CTRL + ALT + O, with repeat suppressed. A conflict is reported;
            # never replace another application's shortcut or install a hook.
            self.registered = bool(user32.RegisterHotKey(None, self.ID, 0x4003, ord('O')))
            self.ready.set()
            if not self.registered:return
            message = wintypes.MSG()
            while not self.stopping.is_set() and user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == self.WM_HOTKEY and message.wParam == self.ID:
                    try:self.callback()
                    except Exception:print('Could not show the OpenPresence window from the global shortcut.')
        finally:
            if self.registered:user32.UnregisterHotKey(None, self.ID)
            self.registered = False
            self.ready.set()

    def stop(self):
        self.stopping.set()
        if self.thread_id is not None:
            user32 = ctypes.WinDLL('user32', use_last_error=True)
            user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user32.PostThreadMessageW.restype = wintypes.BOOL
            user32.PostThreadMessageW(self.thread_id, self.WM_QUIT, 0, 0)
        if self.thread is not None and self.thread is not threading.current_thread():self.thread.join(3)


class DesktopControls:
    def __init__(self, window):
        self.window = window
        self.icon = None
        self.hotkey = None
        self.closed = threading.Event()

    def show(self, *_):
        if self.closed.is_set():return
        self.window.show()
        self.window.restore()

    def hide(self, *_):
        if not self.closed.is_set() and self.icon is not None and self.icon.visible:
            self.window.hide()

    def quit(self, *_):
        if not self.closed.is_set():self.window.destroy()

    def start(self, *, global_shortcut=False, tray_module=None, image_module=None):
        if sys.platform != 'win32' or self.closed.is_set():return
        try:
            if tray_module is None:import pystray as tray_module
            if image_module is None:from PIL import Image as image_module
            # Original app mark, generated locally; no external icon asset.
            image = image_module.new('RGBA', (64, 64), '#182629')
            from PIL import ImageDraw
            draw = ImageDraw.Draw(image)
            draw.ellipse((9, 9, 55, 55), outline='#b5dfca', width=4)
            draw.ellipse((24, 24, 40, 40), fill='#b5dfca')
            item = tray_module.MenuItem
            menu = tray_module.Menu(item('Open OpenPresence', self.show, default=True),
                                   item('Hide window', self.hide),
                                   item('Quit OpenPresence', self.quit))
            self.icon = tray_module.Icon('openpresence', image, 'OpenPresence — running', menu)
            self.icon.run_detached()
        except Exception:
            if self.icon is not None:
                try:self.icon.stop()
                except Exception:pass
            self.icon = None
            print('Windows tray unavailable. The app window remains open; closing it quits OpenPresence.')
        if global_shortcut:
            self.hotkey = WindowsHotkey(self.show)
            if not self.hotkey.start():
                print('Ctrl+Alt+O unavailable. Another app may own it; use the window or tray instead.')
        if self.closed.is_set():self.stop()

    def stop(self):
        self.closed.set()
        if self.hotkey is not None:self.hotkey.stop()
        if self.icon is not None:
            try:self.icon.stop()
            except Exception:pass
