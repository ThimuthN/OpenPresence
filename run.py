"""Loopback application launcher with an optional native WebView host."""
import argparse
import os
import re
from urllib.parse import urlsplit
import socket
import sys
import threading
import time
import webbrowser
import uvicorn
from openpresence.app import app, BOOTSTRAP_TOKEN


def windowed():
    return sys.platform == 'win32' and getattr(sys, 'frozen', False) and sys.stderr is None


def windows_dialog(message, *, error=False):
    import ctypes
    # MB_SETFOREGROUND brings the dialog forward once, without pinning it above the browser.
    try:
        ctypes.windll.user32.MessageBoxW(None, message, 'OpenPresence', 0x10000 | (0x10 if error else 0x40))
    except (AttributeError, OSError):
        pass  # The caller still stops the service if no dialog can be shown.


def browser_with_stop(url, browser):
    try:
        opened = browser(url)
    except Exception:
        opened = False
    if not opened:
        windows_dialog('Could not open your default browser. OpenPresence will stop.', error=True)
        return
    windows_dialog('OpenPresence is running in your browser.\n\n'
                   'Leave this dialog open while you work. Select OK to stop OpenPresence.')


def wait_ready(server, thread=None, timeout=10):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if server.started:
            return True
        if server.should_exit or (thread is not None and not thread.is_alive()):
            return False
        time.sleep(.05)
    return False


class CharacterWindowHost:
    """Narrow native bridge: only the companion and presentation views at our own origin."""
    def __init__(self,module,owner_url):
        u=urlsplit(owner_url)
        if u.scheme!='http' or u.hostname!='127.0.0.1' or u.username or u.password:
            raise ValueError('Native character window requires the local service.')
        self._origin=f'http://127.0.0.1:{u.port or 80}'
        self._module=module
        self._lock=threading.Lock()
        self._window=None
        self._key=None
        self._revision=0
        self._shutdown=False

    @staticmethod
    def _destroy(window):
        if window is not None:
            try:window.destroy()
            except Exception:pass  # already closed by the user or GUI teardown

    def open_character(self,key):
        return self._open_view(key, stage=False)

    def open_stage(self,key):
        return self._open_view(key, stage=True)

    def _open_view(self,key,*,stage):
        if not isinstance(key,str) or not re.fullmatch(r'[0-9a-f]{32}',key):
            raise ValueError('Invalid character view key.')
        # GUI calls can synchronously wait for callbacks on another thread.
        # Never hold the state lock while creating or destroying a window.
        with self._lock:
            if self._shutdown:return {'opened':False}
            self._revision+=1
            revision=self._revision
            old,self._window=self._window,None
            self._key=key
        self._destroy(old)
        with self._lock:
            if revision!=self._revision:return {'opened':False}
        window=None
        closed_early=False
        try:
            if stage:
                window=self._module.create_window('OpenPresence — AI presenter',
                    self._origin+'/assets/stage.html#'+key,width=1060,height=660,
                    min_size=(360,320),background_color='#eae9e0')
            else:
                window=self._module.create_window('OpenPresence — Companion',self._origin+'/assets/presence.html#'+key,width=360,height=420,min_size=(260,300),on_top=True,background_color='#182629')
            if window is None:raise RuntimeError('Native character window could not open.')
            if hasattr(window,'events'):
                def closed():
                    nonlocal closed_early
                    with self._lock:
                        closed_early=True
                        if self._window is window:
                            self._window=None
                            self._key=None
                window.events.closed += closed
            with self._lock:
                current=revision==self._revision and not closed_early
                if current:self._window=window
                elif revision==self._revision:self._key=None
            if not current:self._destroy(window)
            return {'opened':current}
        except Exception:
            self._destroy(window)
            with self._lock:
                if revision==self._revision:self._key=None
            raise

    def close_character(self,key=None):
        # A delayed close from an obsolete browser generation must not
        # destroy a newer companion window.
        with self._lock:
            if key is not None and key!=self._key:return {'closed':False}
            self._revision+=1
            window,self._window=self._window,None
            self._key=None
        self._destroy(window)
        return {'closed':True}

    def shutdown(self):
        with self._lock:self._shutdown=True
        self.close_character()


def launch_native(server,url,module,browser=webbrowser.open,global_shortcut=False):
    """Run Uvicorn off the GUI thread; close it when the native window closes."""
    thread=threading.Thread(target=server.run,daemon=True,name='openpresence-api')
    thread.start()
    try:
        if not wait_ready(server,thread):
            raise RuntimeError('Local OpenPresence service did not start.')
        if module is None:
            browser_with_stop(url, browser)
            return False
        try:
            from openpresence.desktop_controls import DesktopControls
            host=CharacterWindowHost(module,url)
            main=module.create_window('OpenPresence',url,width=1280,height=850,min_size=(760,540),js_api=host)
            if hasattr(main,'events'):main.events.closed += host.shutdown
            controls=DesktopControls(main)
            if hasattr(main,'events'):main.events.closed += controls.stop
            def setup_controls():
                if main is not None:controls.start(global_shortcut=global_shortcut)
            try:module.start(setup_controls,debug=False)
            finally:
                controls.stop()
                host.shutdown()
            return True
        except Exception as exc:
            if windowed():
                browser_with_stop(url, browser)
                return False
            print(f'Native window unavailable ({type(exc).__name__}). Opening the local browser instead. Press Ctrl+C here to stop.')
            browser(url)
            while thread.is_alive() and not server.should_exit:
                thread.join(.2)
            return False
    except KeyboardInterrupt:
        return False
    finally:
        server.should_exit=True
        thread.join(15)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--native',action='store_true',help='Use the optional native WebView desktop host')
    parser.add_argument('--browser',action='store_true',help='Force the external browser instead of the native host')
    parser.add_argument('--global-shortcut',action='store_true',help='Opt in to Ctrl+Alt+O to show the Windows native window; does not activate audio')
    parser.add_argument('--conversation', action='store_true',
                        help='Warm bundled speech and keep the installed model ready for conversation')
    args=parser.parse_args()
    if args.conversation and getattr(sys, 'frozen', False):
        os.environ.setdefault('OPENPRESENCE_KEEP_MODEL', 'gpu')
        os.environ.setdefault('OPENPRESENCE_WARM_RECOGNITION', '1')
        os.environ.setdefault('OPENPRESENCE_QWEN_QUICK_START', '1')
    with socket.socket() as sock:
        try:sock.bind(('127.0.0.1',args.port))
        except OSError:
            if windowed() and not args.no_browser:
                windows_dialog(f'OpenPresence cannot use port {args.port}. Check for an existing '
                               'OpenPresence window or close the other application using that port.', error=True)
                raise SystemExit(1) from None
            raise SystemExit('OpenPresence port is busy. Close the existing instance or use --port 8766.')
    url=f'http://127.0.0.1:{args.port}/#op={BOOTSTRAP_TOKEN}'
    if args.no_browser: print('Local service only. Start the app through its launcher to open an authorized window.',flush=True)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=args.port,access_log=False,use_colors=False))
    if not args.no_browser and not args.browser and (args.native or getattr(sys,'frozen',False)):
        try:
            import webview
        except ImportError:
            print('Optional native desktop host not installed. Opening browser. See README.md.')
        else:
            launch_native(server,url,webview,global_shortcut=args.global_shortcut)
            return
    if not args.no_browser and windowed():
        launch_native(server, url, None, browser=webbrowser.open)
        return
    if not args.no_browser:
        def launch():
            if wait_ready(server):webbrowser.open(url)
        threading.Thread(target=launch,daemon=True).start()
    server.run()

if __name__=='__main__':main()
