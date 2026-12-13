import threading
import time
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN

class FakeCamera:
    device='Fixture virtual camera'
    def __init__(self): self.frames=[];self.closed=False
    def __enter__(self):return self
    def __exit__(self,*args):self.closed=True
    def send(self,frame): self.frames.append(frame)

@pytest.fixture
def camera_fixture(monkeypatch):
    from openpresence import camera
    device=FakeCamera()
    stream=camera.CameraOutput(factory=lambda:device,stale_seconds=.25)
    monkeypatch.setattr('openpresence.app.camera_output',stream,raising=False)
    yield stream,device
    stream.stop()

def test_camera_frames_require_owner_consent_and_active_session(camera_fixture):
    from openpresence.camera import FRAME_BYTES
    stream,device=camera_fixture
    with TestClient(app) as c:
        h={'x-op-token':TOKEN}
        assert c.post('/api/camera/start',json={'consent':True}).status_code==403
        assert c.post('/api/camera/start',headers=h,json={'consent':False}).status_code==400
        response=c.post('/api/camera/start',headers=h,json={'consent':True})
        assert response.status_code==200,response.text
        sid=response.json()['session']
        assert response.json()['state']=='running'
        frame=bytes([19,37,53])*(FRAME_BYTES//3)
        assert c.post('/api/camera/frame',headers={**h,'x-op-camera':'bad'},content=frame).status_code==409
        assert c.post('/api/camera/frame',headers={**h,'x-op-camera':sid},content=b'bad').status_code==400
        assert c.post('/api/camera/frame',headers={**h,'x-op-camera':sid},content=frame).status_code==200
        for _ in range(50):
            if frame in device.frames:break
            time.sleep(.01)
        assert frame in device.frames
        assert c.post('/api/camera/stop',headers={**h,'x-op-camera':'bad'}).status_code==409
        assert c.post('/api/camera/stop',headers={**h,'x-op-camera':sid}).status_code==200
        assert device.closed
        assert c.post('/api/camera/frame',headers={**h,'x-op-camera':sid},content=frame).status_code==409

def test_camera_stops_after_frame_source_disappears(camera_fixture):
    stream,device=camera_fixture
    stream.start()
    for _ in range(100):
        if device.closed:break
        time.sleep(.01)
    assert device.closed
    assert stream.status()['state']=='error'
    assert 'stopped arriving' in stream.status()['message']

def test_camera_cannot_start_twice_and_recovers_from_failure():
    from openpresence.camera import CameraOutput
    def fail():raise RuntimeError('device is missing')
    stream=CameraOutput(factory=fail)
    with pytest.raises(RuntimeError):stream.start()
    assert stream.status()['state']=='error'
    device=FakeCamera();stream._factory=lambda:device
    sid=stream.start()['session']
    with pytest.raises(RuntimeError,match='already'):stream.start()
    stream.stop(sid)
    assert device.closed and stream.status()['state']=='idle'
