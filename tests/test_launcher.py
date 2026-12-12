import threading
from types import SimpleNamespace
from unittest.mock import Mock
import run

class Server:
    started=False
    should_exit=False
    def run(self):
        self.started=True
        while not self.should_exit:
            threading.Event().wait(.001)

def test_native_window_lifecycle():
    server=Server(); windows=[];calls=[]
    module=SimpleNamespace(create_window=lambda *a,**kw:windows.append((a,kw)),start=lambda **kw:calls.append(kw))
    assert run.launch_native(server,'http://127.0.0.1:8765',module) is True
    assert windows[0][0]==('OpenPresence','http://127.0.0.1:8765')
    assert windows[0][1]['min_size']==(760,540)
    assert calls==[{'debug':False}]
    assert server.should_exit

def test_native_unavailable_uses_browser():
    server=Server();module=SimpleNamespace(create_window=Mock(side_effect=RuntimeError('no webview')),start=Mock())
    # Browser fallback must reuse the same already-started server, not launch another server.
    opened=[]
    def browser(url):
        opened.append(url);server.should_exit=True
    assert run.launch_native(server,'http://127.0.0.1:8765',module,browser=browser) is False
    assert opened==['http://127.0.0.1:8765'] and server.should_exit

def test_native_character_host_restricts_url_and_replaces_window():
    class Window:
        def __init__(self): self.destroyed=False
        def destroy(self): self.destroyed=True
    calls=[]
    def create(*args,**kwargs):
        window=Window();calls.append((args,kwargs,window));return window
    host=run.CharacterWindowHost(SimpleNamespace(create_window=create),'http://127.0.0.1:8765/#op=private-owner-capability')
    import pytest
    for key in ['https://evil.test','a'*31,'a'*33,'../secret']:
        with pytest.raises(ValueError):host.open_character(key)
    assert not calls
    assert host.open_character('a'*32)['opened']
    args,opts,first=calls[0]
    assert args[1]=='http://127.0.0.1:8765/assets/presence.html#'+'a'*32
    assert opts['on_top'] and 'js_api' not in opts
    host.open_character('b'*32);assert first.destroyed
    host.close_character();assert calls[-1][2].destroyed
    host.close_character()
