import io
import os
import wave
from pathlib import Path

import pytest

from openpresence.sapi_timing import parse_poses, synthesize_sapi_timed
from openpresence.voice import voice_available


def test_maps_native_visemes_and_closes_at_audio_end():
    assert parse_poses('0,21\n50,6\n100,7\n150,18',200)==[
        [0,'closed'],[50,'wide'],[100,'round'],[150,'teeth'],[200,'closed']]


@pytest.mark.parametrize('raw',['','0,21','0,6\n-1,7','2,23','2,6\n201,7','not,a,pose','0,6\n'*4097])
def test_invalid_timing_falls_back(raw):
    assert parse_poses(raw,200)==[]


def test_worker_passes_text_only_as_file(monkeypatch):
    from openpresence import sapi_timing
    text='He said "$env:OP_WAV"; café.'
    def run(command, *, env, **kwargs):
        assert text not in command[-1]
        assert Path(env['OP_TEXT']).read_text(encoding='utf-8-sig')==text
        assert kwargs['timeout']==60 and kwargs['check']
        with wave.open(env['OP_WAV'],'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(16000);out.writeframes(b'\0'*6400)
        Path(env['OP_POSES']).write_text('0,21\n50,6\n100,7',encoding='utf-8')
    monkeypatch.setattr(sapi_timing.subprocess,'run',run)
    wav,poses=synthesize_sapi_timed(text,165)
    assert wav[:4]==b'RIFF' and poses[-1]==[200,'closed']


@pytest.mark.skipif(os.name!='nt' or not voice_available(),reason='Requires actual Windows SAPI')
def test_native_windows_sapi_timing():
    diagnostics={}
    audio,poses=synthesize_sapi_timed('Mom, we see you. Hello from OpenPresence.',165,diagnostics=diagnostics)
    with wave.open(io.BytesIO(audio)) as wav:
        end=wav.getnframes()*1000//wav.getframerate()
    # The GitHub Windows runner uses an English voice. Other languages may
    # produce no timing; never claim actual timing from that fallback.
    assert len(poses)>5 and poses[-1]==[end,'closed'], repr(diagnostics)
    assert {p for _,p in poses}>={'closed','round','wide'}


def test_worker_uses_synchronous_event_queue_and_reports_only_metadata(monkeypatch):
    from openpresence import sapi_timing
    def run(command, *, env, **kwargs):
        assert 'synth.Speak(File.ReadAllText(textPath))' in command[-1]
        assert 'SpeakAsync(' not in command[-1]
        assert 'synth.Voice.SupportedAudioFormats' in command[-1]
        assert 'synth.SetOutputToWaveFile(wavPath, native)' in command[-1]
        with wave.open(env['OP_WAV'],'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(16000);out.writeframes(b'\0'*6400)
        Path(env['OP_POSES']).write_text('0,21\n50,6\n100,7',encoding='utf-8')
        Path(env['OP_POSES']+'.culture').write_text('en-US',encoding='utf-8')
    monkeypatch.setattr(sapi_timing.subprocess,'run',run)
    diagnostics={}
    _, poses=synthesize_sapi_timed('Private test text',165,diagnostics=diagnostics)
    assert diagnostics=={'culture':'en-US','duration_ms':200,'event_count':3,'pose_count':4,
                         'first_ms':0,'last_ms':100,'ordered':True,'sample_rate':16000}
    assert poses[-1]==[200,'closed']
