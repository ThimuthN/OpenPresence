import sys
import types
import struct
import pytest
from openpresence import voice

class FakePipeline:
    calls=[]
    def __init__(self,**kwargs): self.calls.append(kwargs)
    def __call__(self,text,voice,speed):
        self.calls.append((text,voice,speed))
        yield ('text','phones',[0.0,0.5,-0.5]*800)

def test_neural_adapter_encodes_local_wav(monkeypatch):
    monkeypatch.setitem(sys.modules,'kokoro',types.SimpleNamespace(KPipeline=FakePipeline))
    monkeypatch.setattr(voice,'_neural_pipelines',{})
    data=voice.synthesize('Hello',165,'kokoro','af_heart')
    assert data[:4]==b'RIFF' and data[8:12]==b'WAVE'
    assert struct.unpack_from('<I',data,24)[0]==24000
    assert FakePipeline.calls[-1]==('Hello','af_heart',1.0)
    assert FakePipeline.calls[-2]['device']=='cpu'

def test_unknown_voice_not_accepted():
    with pytest.raises(ValueError):voice.synthesize('Hello',165,'kokoro','../../unknown')
