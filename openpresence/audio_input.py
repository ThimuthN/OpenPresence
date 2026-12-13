"""Bounded in-memory audio decoding for browser microphone recordings.

PyAV is an optional dependency installed by faster-whisper. This is not a
native-code sandbox: resource and format checks reduce accidental overload.
"""
import io
import time

SAMPLE_RATE = 16000
MAX_SECONDS = 65  # Browser manual recording cap is 60 s; allow encoder padding.
MAX_INPUT_BYTES = 12_000_000


class AudioInputError(ValueError):
    pass


class AudioTooLong(AudioInputError):
    pass


def container_format(data):
    if data[:4] == b'RIFF' and data[8:12] == b'WAVE':
        return 'wav'
    if data[:4] == b'\x1a\x45\xdf\xa3':
        return 'matroska'
    if data[:4] == b'OggS':
        return 'ogg'
    if data[4:8] == b'ftyp':
        return 'mov'
    raise AudioInputError('Unsupported recording format. Use WAV, WebM, Ogg or MP4 audio.')


def decode_recording(data, *, max_seconds=MAX_SECONDS):
    if not data or len(data) > MAX_INPUT_BYTES:
        raise AudioTooLong('Record a shorter clip (maximum 12 MB).')
    format_name = container_format(data)
    try:
        import av
        import numpy as np
    except ImportError:
        raise RuntimeError('Install optional microphone transcription dependencies first.') from None

    def reject_external(*args, **kwargs):
        raise AudioInputError('External audio references are not supported.')

    max_samples = int(max_seconds * SAMPLE_RATE)
    total = 0
    source_seconds = 0.0
    pcm = io.BytesIO()
    resampler = av.audio.resampler.AudioResampler(format='s16', layout='mono', rate=SAMPLE_RATE)
    deadline = time.monotonic() + 20

    def append(frame):
        nonlocal total
        total += frame.samples
        if total > max_samples:
            raise AudioTooLong('Recording exceeds the 65-second decoded-audio limit.')
        pcm.write(frame.to_ndarray().tobytes())

    try:
        # Do not allow autodetection of playlists/network demuxers. Deny
        # secondary file/URL opens and disable MP4 external data references.
        options = {'protocol_whitelist': 'pipe'}
        if format_name == 'mov':
            options.update(enable_drefs='0', use_absolute_path='0')
        with av.open(io.BytesIO(data), mode='r', format=format_name,
                     options=options, io_open=reject_external) as container:
            if len(container.streams.audio) != 1 or len(container.streams) != 1:
                raise AudioInputError('Use a recording with one audio track and no video.')
            stream = container.streams.audio[0]
            if stream.duration is not None and stream.time_base is not None:
                if float(stream.duration * stream.time_base) > max_seconds + 0.25:
                    raise AudioTooLong('Recording exceeds the 65-second decoded-audio limit.')
            for i, frame in enumerate(container.decode(audio=0)):
                if i >= 100_000 or time.monotonic() > deadline:
                    raise AudioInputError('Recording is too complex to decode. Try a shorter clip.')
                if not 8000 <= frame.sample_rate <= 192000 or len(frame.layout.channels) not in (1, 2):
                    raise AudioInputError('Unsupported audio sample rate or channel layout.')
                source_seconds += frame.samples / frame.sample_rate
                if source_seconds > max_seconds + 0.01:
                    raise AudioTooLong('Recording exceeds the 65-second decoded-audio limit.')
                frame.pts = None
                for output in resampler.resample(frame):
                    append(output)
            for output in resampler.resample(None):
                append(output)
    except AudioInputError:
        raise
    except Exception:
        raise AudioInputError('Invalid or unreadable microphone recording. Try recording again.') from None
    if not total or pcm.tell() != total * 2:
        raise AudioInputError('No valid audio samples found in the recording.')
    return np.frombuffer(pcm.getbuffer(), dtype=np.int16).astype(np.float32) / 32768.0
