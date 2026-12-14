"""Portable, non-secret preferences belonging to one agent."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer, model_validator
from .local_voice import VOICES
from .kitten_voice import VOICES as KITTEN_VOICES
from .voice import validate_selection
from .qwen_voice import PRESETS


# p1 is a portrait. f1 encodes a species, palettes and optional human hair.
# The optional final two digits select a face family and outfit (legacy defaults 00).
Avatar = Annotated[str, Field(pattern=r'^(nova|orbit|miso|aster|sage|ink(-0[0-2])?|f1-([0-4][0-4][0-4][0-3][0-2](-0[0-2])?|5[0-4][0-4][0-3][0-2][0-3][0-2](-[0-3][0-2])?)|p1-[0-4][0-2][0-3][0-3][01][01])$')]


VoiceID = Literal[*VOICES, *KITTEN_VOICES, *PRESETS]


class VoiceSelection(BaseModel):
    voice_provider: Literal['system', 'kokoro', 'studio', 'kitten', 'qwen'] = 'system'
    voice: VoiceID = 'af_heart'
    rate: int = Field(default=165, ge=100, le=300)
    voice_design: str | None = Field(default=None, max_length=300, pattern=r'^[^\x00-\x1f\x7f]*$')
    mix_voice: Literal[*VOICES] | None = None
    mix_percent: int = Field(default=0, ge=0, le=100, strict=True)

    @model_validator(mode='after')
    def check_voice(self):
        if self.voice_design is not None and self.voice_provider != 'qwen':
            raise ValueError('Voice direction requires VoiceDesign.')
        if self.voice_provider == 'qwen' and self.rate != 165:
            raise ValueError('Describe VoiceDesign pace in the direction instead.')
        validate_selection(self.voice_provider, self.voice, self.mix_voice, self.mix_percent)
        return self


class VoicePreferences(VoiceSelection):
    model_config = ConfigDict(extra='forbid', strict=True)
    speak: bool = True

    @model_serializer(mode='wrap')
    def portable(self, serialize):
        # Keep unblended agents readable by the previous backup format.
        result = serialize(self)
        if not self.voice_design:
            result.pop('voice_design', None)
        if self.mix_voice is None:
            result.pop('mix_voice', None)
            result.pop('mix_percent', None)
        return result


class EnginePreferences(BaseModel):
    """Machine-local, non-secret connection preset. Activation is separate."""
    model_config = ConfigDict(extra='forbid', strict=True)
    provider: Literal['ollama','compatible','bundled'] = 'ollama'
    endpoint: str = Field(default='http://127.0.0.1:11434',min_length=1,max_length=500)
    model: str = Field(default='qwen3:4b',min_length=1,max_length=200)
    knowledge_mode: Literal['keyword','semantic'] = 'keyword'

    @field_validator('model')
    @classmethod
    def model_name(cls, value):
        if not value.strip() or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Enter a valid model name.')
        return value.strip()
