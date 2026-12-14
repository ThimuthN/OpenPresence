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
    module=SimpleNamespace(create_window=lambda *a,**kw:windows.append((a,kw)),start=lambda setup,**kw:(setup(),calls.append(kw)))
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


def test_windowed_fallback_waits_for_visible_stop_dialog(monkeypatch):
    server = Server()
    module = SimpleNamespace(create_window=Mock(side_effect=RuntimeError('no webview')))
    monkeypatch.setattr(run, 'windowed', lambda: True)
    def dialog(message):
        assert server.started and not server.should_exit
        assert 'OK to stop' in message and 'private-token' not in message
    shown = Mock(side_effect=dialog)
    monkeypatch.setattr(run, 'windows_dialog', shown)
    browser = Mock(return_value=True)
    assert not run.launch_native(server, 'http://127.0.0.1:8765/#op=private-token', module, browser)
    shown.assert_called_once()
    browser.assert_called_once()
    assert server.should_exit


def test_windowed_browser_failure_stops_service(monkeypatch):
    for browser in (Mock(return_value=False), Mock(side_effect=OSError('unavailable'))):
        server = Server()
        shown = Mock()
        monkeypatch.setattr(run, 'windows_dialog', shown)
        assert not run.launch_native(server, 'http://127.0.0.1:8765', None, browser)
        assert shown.call_args.kwargs == {'error': True}
        assert server.should_exit


def test_packaged_conversation_preserves_explicit_choices(monkeypatch):
    server = Server()
    monkeypatch.setattr(run.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(run.sys, 'argv', ['run.py','--no-browser','--port','0','--conversation'])
    monkeypatch.setattr(run.uvicorn, 'Server', lambda config: server)
    server.should_exit = True
    monkeypatch.setenv('OPENPRESENCE_KEEP_MODEL', 'cpu')
    monkeypatch.delenv('OPENPRESENCE_WARM_RECOGNITION', raising=False)
    monkeypatch.delenv('OPENPRESENCE_QWEN_QUICK_START', raising=False)
    try:
        run.main()
        assert run.os.environ['OPENPRESENCE_KEEP_MODEL'] == 'cpu'
        assert run.os.environ['OPENPRESENCE_WARM_RECOGNITION'] == '1'
        assert run.os.environ['OPENPRESENCE_QWEN_QUICK_START'] == '1'
    finally:
        run.os.environ.pop('OPENPRESENCE_WARM_RECOGNITION', None)
        run.os.environ.pop('OPENPRESENCE_QWEN_QUICK_START', None)


def test_explicit_windowed_browser_uses_stop_dialog(monkeypatch):
    server = Server()
    monkeypatch.setattr(run, 'windowed', lambda: True)
    monkeypatch.setattr(run.sys, 'argv', ['run.py', '--browser', '--port', '0'])
    monkeypatch.setattr(run.uvicorn, 'Server', lambda config: server)
    monkeypatch.setattr(run.webbrowser, 'open', Mock(return_value=True))
    shown = Mock()
    monkeypatch.setattr(run, 'windows_dialog', shown)
    run.main()
    shown.assert_called_once()
    assert server.should_exit


def test_windowed_busy_port_reports_error_without_launching(monkeypatch):
    import pytest
    monkeypatch.setattr(run, 'windowed', lambda: True)
    monkeypatch.setattr(run.sys, 'argv', ['run.py', '--port', '8765'])
    sock = Mock()
    sock.bind.side_effect = OSError('busy')
    from contextlib import nullcontext
    monkeypatch.setattr(run.socket, 'socket', lambda: nullcontext(sock))
    shown = Mock()
    monkeypatch.setattr(run, 'windows_dialog', shown)
    with pytest.raises(SystemExit) as exit_info:
        run.main()
    assert exit_info.value.code == 1
    assert '8765' in shown.call_args.args[0] and shown.call_args.kwargs['error']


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


def test_native_destroy_can_wait_for_closed_callback():
    class Event:
        def __init__(self):self.callback=None
        def __iadd__(self,fn):self.callback=fn;return self
    class Window:
        def __init__(self):self.events=SimpleNamespace(closed=Event());self.callback_finished=False
        def destroy(self):
            thread=threading.Thread(target=self.events.closed.callback,daemon=True)
            thread.start();thread.join(1)
            self.callback_finished=not thread.is_alive()
    windows=[]
    def create(*args,**kwargs):
        w=Window();windows.append(w);return w
    host=run.CharacterWindowHost(SimpleNamespace(create_window=create),'http://127.0.0.1:8765')
    assert host.open_character('a'*32)['opened']
    assert host.open_character('b'*32)['opened']
    assert windows[0].callback_finished
    assert host.close_character('a'*32)=={'closed':False}
    assert host.close_character('b'*32)=={'closed':True}
    assert windows[1].callback_finished


def test_native_close_while_window_is_being_created():
    entered=threading.Event();finish=threading.Event();window=Mock(spec=['destroy'])
    def create(*args,**kwargs):
        entered.set();assert finish.wait(2);return window
    host=run.CharacterWindowHost(SimpleNamespace(create_window=create),'http://127.0.0.1:8765')
    result=[]
    thread=threading.Thread(target=lambda:result.append(host.open_character('a'*32)))
    thread.start()
    try:
        assert entered.wait(1)
        assert host.close_character('a'*32)=={'closed':True}
    finally:finish.set();thread.join(3)
    assert result==[{'opened':False}]
    window.destroy.assert_called_once()
    host.shutdown()
    assert host.open_character('b'*32)=={'opened':False}
