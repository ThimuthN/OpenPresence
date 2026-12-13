"""Portable, non-secret preferences belonging to one agent."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


# p1 is a portrait. f1 encodes a species, palettes and optional human hair.
# The optional final two digits select a face family and outfit (legacy defaults 00).
Avatar = Annotated[str, Field(pattern=r'^(nova|orbit|miso|aster|sage|ink(-0[0-2])?|f1-([0-4][0-4][0-4][0-3][0-2](-0[0-2])?|5[0-4][0-4][0-3][0-2][0-3][0-2](-[0-3][0-2])?)|p1-[0-4][0-2][0-3][0-3][01][01])$')]


class VoicePreferences(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    voice_provider: Literal['system', 'kokoro', 'studio'] = 'system'
    voice: Literal['af_heart', 'am_michael', 'bf_emma', 'bm_george'] = 'af_heart'
    rate: int = Field(default=165, ge=100, le=300)
    speak: bool = True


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
