"""Windows System.Speech audio-clock visemes, with bounded metadata.

No user text is interpolated into PowerShell or C#. English SAPI IDs are
mapped to the same six coarse poses used by the bundled character rigs.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave

# AudioPosition and English viseme groups: Microsoft System.Speech
# SpeechSynthesizer.VisemeReached documentation (SAPI IDs 0 through 21).
POSES = ('closed', 'open', 'open', 'round', 'wide', 'open', 'wide',
         'round', 'round', 'open', 'round', 'open', 'neutral', 'neutral',
         'neutral', 'teeth', 'round', 'teeth', 'teeth', 'neutral', 'neutral', 'closed')
MAX_EVENTS = 4096
MAX_HEADER = 5500

SCRIPT = r'''$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$code = @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Speech.Synthesis;
using System.Speech.AudioFormat;
using System.Threading;
public static class OpenPresenceSapi {
    public static void Run(string textPath, string wavPath, string posePath, int rate) {
        SynchronizationContext.SetSynchronizationContext(null);
        var events = new List<string>();
        var gate = new object();
        bool overflow = false;
        using (var synth = new SpeechSynthesizer()) {
            synth.Rate = Math.Max(-10, Math.Min(10, (int)Math.Round((rate - 165) / 15.0)));
            bool english = synth.Voice.Culture.TwoLetterISOLanguageName == "en";
            File.WriteAllText(posePath + ".culture", synth.Voice.Culture.Name);
            if (english) synth.VisemeReached += delegate(object sender, VisemeReachedEventArgs e) {
                lock (gate) {
                    if (events.Count >= 4096) { overflow = true; return; }
                    events.Add(((long)Math.Floor(e.AudioPosition.TotalMilliseconds)).ToString(CultureInfo.InvariantCulture)
                        + "," + e.Viseme.ToString(CultureInfo.InvariantCulture));
                }
            };
            // Synchronous Speak drains the managed speech event queue before
            // returning. The parent process enforces the hard timeout.
            // Avoid resampling where the installed voice advertises native PCM.
            // System.Speech AudioFileOut can calculate event duration using
            // the input byte rate after writing converted output bytes.
            SpeechAudioFormatInfo native = null;
            foreach (var format in synth.Voice.SupportedAudioFormats) {
                if (format.EncodingFormat == EncodingFormat.Pcm &&
                    format.BitsPerSample == 16 && format.ChannelCount == 1 &&
                    format.SamplesPerSecond >= 8000 && format.SamplesPerSecond <= 48000) {
                    native = format; break;
                }
            }
            if (native != null) {
                File.WriteAllText(posePath + ".format", native.SamplesPerSecond.ToString(CultureInfo.InvariantCulture));
                synth.SetOutputToWaveFile(wavPath, native);
            } else {
                synth.SetOutputToWaveFile(wavPath);
            }
            synth.Speak(File.ReadAllText(textPath));
            synth.SetOutputToNull();
            lock (gate) File.WriteAllLines(posePath, overflow ? new string[0] : events.ToArray());
        }
    }
}
'@
Add-Type -TypeDefinition $code -ReferencedAssemblies @('System.dll', [System.Speech.Synthesis.SpeechSynthesizer].Assembly.Location)
[OpenPresenceSapi]::Run($env:OP_TEXT, $env:OP_WAV, $env:OP_POSES, [int]$env:OP_RATE)
'''


def parse_poses(raw, duration_ms):
    if not 0 < duration_ms <= 180000 or len(raw) > 65536:
        return []
    rows = raw.splitlines()
    if not rows or len(rows) > MAX_EVENTS:
        return []
    result = [[0, 'closed']]
    previous = -1
    try:
        for row in rows:
            time, index = map(int, row.split(','))
            if time < previous or not 0 <= time <= duration_ms or not 0 <= index < len(POSES):
                return []
            previous = time
            pose = POSES[index]
            if result[-1][0] == time:
                result[-1] = [time, pose]
            elif result[-1][1] != pose:
                result.append([time, pose])
    except (ValueError, TypeError):
        return []
    if not any(pose != 'closed' for _, pose in result):
        return []
    if result[-1][0] == duration_ms:
        result[-1] = [duration_ms, 'closed']
    else:
        result.append([duration_ms, 'closed'])
    return result if len(json.dumps(result, separators=(',', ':'))) <= MAX_HEADER else []


def parse_byte_poses(raw, frames, rate, block_align):
    """Convert native stream byte offsets using the actual WAV, never fit a clock."""
    if not (0 < frames <= rate * 180 and 8000 <= rate <= 48000 and block_align in (2,4)) or len(raw)>65536:
        return []
    rows=raw.splitlines()
    if not rows or len(rows)>MAX_EVENTS:
        return []
    converted=[]
    previous=-1
    try:
        for row in rows:
            offset,index=map(int,row.split(','))
            if not previous<=offset<=frames*block_align or offset<0 or offset%block_align or not 0<=index<len(POSES):
                return []
            previous=offset
            converted.append(f'{offset*1000//(rate*block_align)},{index}')
    except (ValueError,TypeError):
        return []
    return parse_poses('\n'.join(converted),frames*1000//rate)


def native_worker():
    # PyInstaller resolves __file__ inside its bundled data root. No PATH lookup.
    return Path(__file__).resolve().parents[1]/'native'/'bin'/'op-sapi.exe'


def synthesize_native(text,rate,worker,diagnostics=None):
    with tempfile.TemporaryDirectory(prefix='op-sapi-native-') as folder:
        root=Path(folder)
        source,output,poses=(root/n for n in ('text.txt','speech.wav','poses.txt'))
        source.write_text(text,encoding='utf-8-sig')
        subprocess.run([str(worker),str(source),str(output),str(poses),str(rate)],
                       capture_output=True,check=True,timeout=60,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if not 44<=output.stat().st_size<=24_000_000:
            raise ValueError('Invalid native speech output size.')
        audio=output.read_bytes()
        with wave.open(io.BytesIO(audio)) as wav:
            frames,rate_hz,align=wav.getnframes(),wav.getframerate(),wav.getsampwidth()*wav.getnchannels()
            if not 0<frames<=rate_hz*180 or wav.getsampwidth()!=2 or wav.getnchannels()!=1:
                raise ValueError('Invalid native speech format.')
            if len(wav.readframes(frames))!=frames*align:
                raise ValueError('Truncated native WAV.')
        raw=poses.read_text(encoding='utf-8') if poses.stat().st_size<=65536 else ''
        timeline=parse_byte_poses(raw,frames,rate_hz,align)
        if diagnostics is not None:
            diagnostics.update(backend='native-byte-offset',sample_rate=rate_hz,
                               duration_ms=frames*1000//rate_hz,event_count=len(raw.splitlines()),pose_count=len(timeline))
        return audio,timeline


def synthesize_sapi_timed(text, rate, *, diagnostics=None):
    if not 100 <= rate <= 300:
        raise ValueError('Speech rate must be between 100 and 300.')
    worker=native_worker()
    if os.name=='nt' and worker.is_file():
        try:
            return synthesize_native(text,rate,worker,diagnostics)
        except (OSError,subprocess.SubprocessError,ValueError,wave.Error,EOFError):
            # The ordinary managed adapter is retained for unsupported voices.
            pass
    with tempfile.TemporaryDirectory(prefix='op-sapi-') as folder:
        root = Path(folder)
        source, output, poses = (root / name for name in ('text.txt', 'speech.wav', 'poses.txt'))
        source.write_text(text, encoding='utf-8-sig')
        env = dict(os.environ, OP_TEXT=str(source), OP_WAV=str(output), OP_POSES=str(poses), OP_RATE=str(rate))
        subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', SCRIPT],
                       env=env, capture_output=True, check=True, timeout=60)
        if not 44 <= output.stat().st_size <= 24_000_000:
            raise ValueError('Invalid speech output size.')
        audio = output.read_bytes()
        with wave.open(io.BytesIO(audio)) as wav:
            sample_rate = wav.getframerate()
            duration_ms = wav.getnframes() * 1000 // sample_rate
        if not 0 < duration_ms <= 180000:
            raise ValueError('Invalid speech output duration.')
        try:
            raw = poses.read_text(encoding='utf-8-sig') if poses.stat().st_size <= 65536 else ''
        except (OSError, UnicodeError):
            raw = ''
        timeline = parse_poses(raw, duration_ms)
        if diagnostics is not None:
            culture = Path(str(poses) + '.culture')
            try:
                voice_culture = culture.read_text(encoding='utf-8-sig')[:32] if culture.stat().st_size <= 128 else ''
            except (OSError, UnicodeError):
                voice_culture = ''
            diagnostics.update(culture=voice_culture, duration_ms=duration_ms,
                               event_count=len(raw.splitlines()), pose_count=len(timeline))
            diagnostics['sample_rate'] = sample_rate
            try:
                fmt = Path(str(poses) + '.format')
                if fmt.stat().st_size <= 32:
                    diagnostics['native_sample_rate'] = int(fmt.read_text(encoding='utf-8-sig'))
            except (OSError, UnicodeError, ValueError):
                pass
            try:
                pairs = [tuple(map(int,row.split(','))) for row in raw.splitlines()]
                times = [t for t,_ in pairs]
                invalid_indices = sum(not 0<=i<len(POSES) for _,i in pairs)
                if invalid_indices:diagnostics['invalid_indices']=invalid_indices
                if times and (min(times)<0 or max(times)>duration_ms):diagnostics['outside_audio']=True
                diagnostics.update(first_ms=min(times), last_ms=max(times),
                                   ordered=times == sorted(times))
            except (ValueError, IndexError):
                pass
        return audio, timeline
