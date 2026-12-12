"""Isolated eSpeak worker. Generates WAV and a matching, bounded viseme timeline.

ABI checked against eSpeak 1.48.15 and eSpeak NG public speak_lib.h. This is
an adapter to a user-installed system library; no engine code is bundled.
"""
import ctypes as C
from ctypes.util import find_library
import io
import json
import struct
import sys
import wave

MAX_SECONDS=180
MAX_EVENTS=4096


class EventId(C.Union):
    _fields_=[('number',C.c_int),('name',C.c_char_p),('string',C.c_char*8)]


class Event(C.Structure):
    _fields_=[('type',C.c_int),('unique_identifier',C.c_uint),('text_position',C.c_int),('length',C.c_int),('audio_position',C.c_int),('sample',C.c_int),('user_data',C.c_void_p),('id',EventId)]


CALLBACK=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event))


def viseme(phone):
    """Map engine IPA events to a compact, language-dependent mouth pose."""
    phone=phone.strip('ˈˌːˑ ')
    if not phone or phone.startswith('_') or phone in {'p','b','m'}:return 'closed'
    if phone[0] in 'uʊoɔwɒ':return 'round'
    if phone[0] in 'iɪeɛæj':return 'wide'
    if phone[0] in 'aɑʌəɜɐ':return 'open'
    if phone[0] in 'fv':return 'teeth'
    return 'neutral'


def generate(text,rate):
    libname=find_library('espeak-ng') or find_library('espeak')
    if not libname:raise RuntimeError('No eSpeak shared library.')
    lib=C.CDLL(libname)
    lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
    lib.espeak_Initialize.restype=C.c_int
    lib.espeak_SetSynthCallback.argtypes=[CALLBACK];lib.espeak_SetSynthCallback.restype=None
    lib.espeak_SetVoiceByName.argtypes=[C.c_char_p];lib.espeak_SetVoiceByName.restype=C.c_int
    lib.espeak_SetParameter.argtypes=[C.c_int,C.c_int,C.c_int];lib.espeak_SetParameter.restype=C.c_int
    lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.POINTER(C.c_uint),C.c_void_p]
    lib.espeak_Synth.restype=C.c_int
    lib.espeak_Terminate.argtypes=[];lib.espeak_Terminate.restype=C.c_int
    sr=lib.espeak_Initialize(2,0,None,0x8003) # synchronous, IPA events, no exit on absent data
    if not 8000<=sr<=48000:raise RuntimeError('Invalid eSpeak sample rate.')
    pcm=bytearray();poses=[];failed=False
    @CALLBACK
    def capture(wav,n,events):
        nonlocal failed
        try:
            if n<0 or len(pcm)+2*n>2*sr*MAX_SECONDS:raise ValueError('Speech limit.')
            if wav and n:pcm.extend(C.string_at(wav,n*2))
            if events:
                for i in range(4096):
                    event=events[i]
                    if event.type==0:break
                    if event.type==7 and len(poses)<MAX_EVENTS:
                        phone=bytes(event.id.string).decode('utf-8','replace')
                        poses.append((event.audio_position,viseme(phone)))
                else:raise ValueError('Event limit.')
            return 0
        except Exception:
            failed=True;return 1
    try:
        lib.espeak_SetSynthCallback(capture)
        if lib.espeak_SetVoiceByName(b'en-us') or lib.espeak_SetParameter(1,rate,0):raise RuntimeError('eSpeak voice unavailable.')
        raw=text.encode('utf-8')+b'\0';buf=C.create_string_buffer(raw)
        if lib.espeak_Synth(buf,len(raw),0,1,0,0x1001,None,None) or failed or not pcm:
            raise RuntimeError('Timed speech synthesis failed.')
    finally:lib.espeak_Terminate()
    duration=len(pcm)*1000//(2*sr)
    timeline=[]
    for ms,shape in sorted(poses,key=lambda x:x[0]):
        if 0<=ms<duration:
            if timeline and timeline[-1][0]==ms:timeline[-1]=[ms,shape]
            elif not timeline or timeline[-1][1]!=shape:timeline.append([ms,shape])
    if not timeline:raise RuntimeError('Engine did not emit phonemes.')
    timeline.append([duration,'closed'])
    if sys.byteorder!='little':
        from array import array
        values=array('h');values.frombytes(pcm);values.byteswap();pcm=values.tobytes()
    audio=io.BytesIO()
    with wave.open(audio,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm)
    return audio.getvalue(),timeline


def main():
    data=json.loads(sys.stdin.buffer.read(20000))
    if not isinstance(data.get('text'),str) or not 1<=len(data['text'])<=3000 or type(data.get('rate')) is not int or not 100<=data['rate']<=300:raise ValueError('Invalid speech input.')
    wav,timeline=generate(data['text'],data['rate'])
    meta=json.dumps(timeline,separators=(',',':')).encode('ascii')
    sys.stdout.buffer.write(struct.pack('<I',len(meta))+meta+wav)


if __name__=='__main__':main()
