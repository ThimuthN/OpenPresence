"""Loopback application launcher with an optional native WebView host."""
import argparse
import re
from urllib.parse import urlsplit
import socket
import sys
import threading
import time
import webbrowser
import uvicorn
from openpresence.app import app, BOOTSTRAP_TOKEN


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
    """Narrow native bridge: only a read-only character view at our own origin."""
    def __init__(self,module,owner_url):
        u=urlsplit(owner_url)
        if u.scheme!='http' or u.hostname!='127.0.0.1' or u.username or u.password:
            raise ValueError('Native character window requires the local service.')
        self._origin=f'http://127.0.0.1:{u.port or 80}'
        self._module=module
        self._lock=threading.RLock()
        self._window=None

    def open_character(self,key):
        if not isinstance(key,str) or not re.fullmatch(r'[0-9a-f]{32}',key):
            raise ValueError('Invalid character view key.')
        with self._lock:
            self.close_character()
            window=self._module.create_window('OpenPresence — Companion',self._origin+'/assets/presence.html#'+key,width=360,height=420,min_size=(260,300),on_top=True,background_color='#182629')
            if window is None: raise RuntimeError('Native character window could not open.')
            self._window=window
            if hasattr(window,'events'):
                def closed():
                    with self._lock:
                        if self._window is window:self._window=None
                window.events.closed += closed
        return {'opened':True}

    def close_character(self):
        with self._lock:
            window=self._window
            self._window=None
            if window is not None:
                try:window.destroy()
                except Exception:pass  # already closed by the user or GUI teardown
        return {'closed':True}


def launch_native(server,url,module,browser=webbrowser.open):
    """Run Uvicorn off the GUI thread; close it when the native window closes."""
    thread=threading.Thread(target=server.run,daemon=True,name='openpresence-api')
    thread.start()
    try:
        if not wait_ready(server,thread):
            raise RuntimeError('Local OpenPresence service did not start.')
        try:
            host=CharacterWindowHost(module,url)
            main=module.create_window('OpenPresence',url,width=1280,height=850,min_size=(760,540),js_api=host)
            if hasattr(main,'events'):main.events.closed += host.close_character
            try:module.start(debug=False)
            finally:host.close_character()
            return True
        except Exception as exc:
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
    args=parser.parse_args()
    with socket.socket() as sock:
        try:sock.bind(('127.0.0.1',args.port))
        except OSError:raise SystemExit('OpenPresence port is busy. Close the existing instance or use --port 8766.')
    url=f'http://127.0.0.1:{args.port}/#op={BOOTSTRAP_TOKEN}'
    if args.no_browser: print('Local service only. Start the app through its launcher to open an authorized window.',flush=True)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=args.port,access_log=False))
    if not args.no_browser and not args.browser and (args.native or getattr(sys,'frozen',False)):
        try:
            import webview
        except ImportError:
            print('Optional native desktop host not installed. Opening browser. See README.md.')
        else:
            launch_native(server,url,webview)
            return
    if not args.no_browser:
        def launch():
            if wait_ready(server):webbrowser.open(url)
        threading.Thread(target=launch,daemon=True).start()
    server.run()

if __name__=='__main__':main()
