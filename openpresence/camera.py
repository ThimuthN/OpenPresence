"""Optional local virtual-camera sink. Only explicitly submitted RGB frames.

This is a user-side virtual webcam, not a meeting-bot camera transport. No
microphone or screen capture and no network service beyond the owner API.
"""
import secrets
import threading
import time

WIDTH, HEIGHT, FPS = 640, 360, 10
FRAME_BYTES = WIDTH * HEIGHT * 3


class _VirtualDevice:
    def __init__(self):
        try:
            import numpy as np
            import pyvirtualcam
        except ImportError:
            raise RuntimeError('Install the optional virtual camera dependencies and a compatible camera driver first.') from None
        self._np = np
        self._cam = pyvirtualcam.Camera(width=WIDTH,height=HEIGHT,fps=FPS,fmt=pyvirtualcam.PixelFormat.RGB)
        self.device = self._cam.device

    def __enter__(self):return self
    def __exit__(self,*args):self._cam.close()
    def send(self,raw):self._cam.send(self._np.frombuffer(raw,dtype=self._np.uint8).reshape(HEIGHT,WIDTH,3))


class CameraOutput:
    def __init__(self,factory=_VirtualDevice,stale_seconds=5):
        self._factory=factory;self._stale_seconds=stale_seconds
        self._lock=threading.Lock();self._thread=None;self._stop=None
        self._session=None;self._state='idle';self._message='';self._device='';self._frame=None;self._last=0

    def status(self):
        with self._lock:return self._status_locked()

    def _status_locked(self):
        return {'state':self._state,'message':self._message,'device':self._device,'width':WIDTH,'height':HEIGHT,'fps':FPS}

    def start(self):
        with self._lock:
            if self._thread and self._thread.is_alive():raise RuntimeError('A virtual camera session is already running or stopping.')
            self._session=secrets.token_urlsafe(24);sid=self._session
            self._stop=threading.Event();ready=threading.Event()
            self._state='starting';self._message='';self._device='';self._frame=None;self._last=time.monotonic()
            self._thread=threading.Thread(target=self._run,args=(self._stop,ready),daemon=True,name='openpresence-camera')
            self._thread.start()
        if not ready.wait(5):
            self.stop(sid)
            raise RuntimeError('The virtual camera driver did not initialize in time.')
        with self._lock:
            if self._state!='running' or sid!=self._session:raise RuntimeError(self._message or 'Virtual camera did not start.')
            return {**self._status_locked(),'session':sid}

    def _run(self,stop,ready):
        try:
            with self._factory() as device:
                with self._lock:
                    if stop.is_set():return
                    self._state='running';self._device=str(device.device)[:160];self._last=time.monotonic()
                ready.set()
                while not stop.is_set():
                    with self._lock:
                        if time.monotonic()-self._last>self._stale_seconds:
                            self._state='error';self._message='Character frames stopped arriving. Restart camera output.';break
                        frame=self._frame
                    if frame is not None:device.send(frame)
                    stop.wait(1/FPS)
        except Exception:
            with self._lock:
                if not stop.is_set():
                    self._state='error';self._message='Virtual camera unavailable. Install its optional runtime and driver, and close other camera producers.'
        finally:
            with self._lock:
                self._frame=None;self._session=None
                if self._state!='error':self._state='idle';self._message='';self._device=''
            ready.set()

    def frame(self,sid,raw):
        if len(raw)!=FRAME_BYTES:raise ValueError('Invalid RGB frame size.')
        with self._lock:
            if not sid or not self._session or not secrets.compare_digest(sid,self._session) or self._state!='running':
                raise RuntimeError('Camera session is not active.')
            self._frame=raw;self._last=time.monotonic()

    def stop(self,sid=None):
        with self._lock:
            if sid is not None and (not self._session or not secrets.compare_digest(sid,self._session)):
                raise RuntimeError('Camera session is not active.')
            thread=self._thread
            if self._stop:self._stop.set()
            self._frame=None;self._session=None
        if thread and thread.is_alive():thread.join(2)
        with self._lock:
            if self._thread is not thread:return self._status_locked()
            if thread and thread.is_alive():
                self._state='error';self._message='Camera driver has not stopped. Close the device or restart OpenPresence.'
            else:self._state='idle';self._message='';self._device=''
            return self._status_locked()
