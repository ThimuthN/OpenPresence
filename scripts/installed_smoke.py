"""Verify real packaged speech over loopback using only synthetic input."""
import argparse
import io
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
import wave


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def verify(port, version, require_timing=True):
    if not 1 <= port <= 65535:
        raise ValueError('Invalid local port.')
    secret = os.environ['OPENPRESENCE_BOOTSTRAP']
    base = f'http://127.0.0.1:{port}'
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(path, headers=None, body=None, limit=65536):
        payload = None if body is None else json.dumps(body).encode()
        req = Request(base+path, data=payload, headers=headers or {})
        with opener.open(req, timeout=90) as response:
            data = response.read(limit+1)
            if len(data)>limit:
                raise RuntimeError('Packaged response exceeded smoke-test limit.')
            return data, response.headers

    try:
        request('/api/session')
    except HTTPError as exc:
        if exc.code != 403:
            raise RuntimeError('Unexpected unauthenticated session response.') from None
    else:
        raise RuntimeError('Packaged application allowed unauthenticated bootstrap.')
    raw,_ = request('/api/session', {'x-op-bootstrap':secret})
    session = json.loads(raw)
    if session['version'] != version or not session['speech']:
        raise RuntimeError('Unexpected packaged version or missing system speech.')
    data,headers = request('/api/speech', {'x-op-token':session['token'],
                                          'Content-Type':'application/json'},
                           {'text':'Mom, we see you. Hello from OpenPresence.', 'timing':True},
                           limit=24_000_000)
    with wave.open(io.BytesIO(data)) as wav:
        duration = wav.getnframes()*1000/wav.getframerate()
        frames = wav.getnframes()
        pcm = wav.readframes(frames)
        if len(pcm)!=frames*wav.getsampwidth()*wav.getnchannels() or not any(pcm):
            raise RuntimeError('Packaged speech returned truncated or silent PCM.')
    if not 0 < duration <= 180000:
        raise RuntimeError('Invalid packaged speech duration.')
    timeline = json.loads(headers.get('X-OP-Visemes','[]'))
    if require_timing and len(timeline)<=5:
        raise RuntimeError('Packaged speech did not return native timing.')
    if timeline:
        allowed = {'closed','open','round','wide','teeth','neutral'}
        times = [ms for ms,pose in timeline if pose in allowed]
        if (len(times)!=len(timeline) or times!=sorted(times) or times[0]<0 or
                times[-1]>duration or duration-times[-1]>=2 or timeline[-1][1]!='closed'):
            raise RuntimeError('Invalid packaged speech timing.')
    return {'version':version,'audio_ms':round(duration),'viseme_events':len(timeline),
            'animation': 'timed' if timeline else 'amplitude-fallback'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port',type=int,required=True)
    parser.add_argument('--version',required=True)
    parser.add_argument('--allow-amplitude-fallback',action='store_true',help='Core preview gate; native timing has a separate strict test.')
    args = parser.parse_args()
    print(json.dumps(verify(args.port,args.version,not args.allow_amplitude_fallback)))
