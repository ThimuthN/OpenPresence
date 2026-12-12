"""Portable, non-secret preferences belonging to one agent."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class VoicePreferences(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    voice_provider: Literal['system', 'kokoro'] = 'system'
    voice: Literal['af_heart', 'am_michael', 'bf_emma', 'bm_george'] = 'af_heart'
    rate: int = Field(default=165, ge=100, le=300)
    speak: bool = True
