"""Optional overrides per agent and character. Clothes and colors are cosmetic."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .preferences import VoicePreferences

Character = Literal[
    'ink', 'fox', 'bear', 'rabbit', 'dragon', 'unicorn', 'human', 'anime',
    'cyber', 'presenter', 'nova', 'aster', 'orbit', 'miso', 'sage', 'portrait',
]


class CharacterSettings(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    personality: str = Field(default='', max_length=800)
    greeting: str = Field(default='', max_length=120, pattern=r'^[^\x00-\x1f\x7f]*$')
    voice: VoicePreferences | None = None


def character_key(avatar):
    """Group the validated avatar codes by the same looks as the chooser."""
    if avatar.startswith('p1-'):
        return 'portrait'
    if avatar.startswith('ink-'):
        return 'ink'
    if avatar.startswith('f1-5'):
        parts = avatar.split('-')
        style = int(parts[2][0]) if len(parts) == 3 else 0
        return ('human', 'anime', 'cyber', 'presenter')[style]
    if avatar.startswith('f1-'):
        return ('fox', 'bear', 'rabbit', 'dragon', 'unicorn')[int(avatar[3])]
    return avatar
