"""Load the companion modules as one classic script for isolated Chromium tests."""
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'web'


def companion_script():
    files = ('conversation-context.js', 'presentation-channel.js', 'voice-turn.js',
             'speech-segments.js', 'aster.js', 'characters.js', 'camera-output.js',
             'meeting-speech.js', 'character-voice.js', 'app.js')
    lines = []
    for filename in files:
        for line in (WEB / filename).read_text(encoding='utf-8').splitlines():
            # Static imports are supplied above. Leave dynamic imports intact.
            if not line.startswith('import '):
                lines.append(line.removeprefix('export '))
    return '\n'.join(lines)
