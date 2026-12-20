"""Request and response models for the API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ProjectType = Literal["general", "advertisement", "social", "educational", "documentary"]
Aspect = Literal["16:9", "9:16", "1:1", "4:5"]
Language = Literal["ar", "en"]


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    project_type: ProjectType = "general"
    aspect: Aspect = "16:9"
    language: Language = "ar"


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    project_type: ProjectType | None = None
    aspect: Aspect | None = None
    language: Language | None = None
    status: Literal["draft", "editing", "exported"] | None = None
    notes: str | None = Field(default=None, max_length=4000)


class AssetOut(BaseModel):
    id: str
    project_id: str
    kind: str
    original_name: str
    size_bytes: int
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    video_codec: str | None = None
    audio_codec: str | None = None
    has_audio: bool = False
    thumbnail_url: str | None = None
    file_url: str
    created_at: str


class ProviderSave(BaseModel):
    provider: Literal["gemini", "openai", "anthropic", "custom"]
    purpose: Literal["planning", "vision"] = "planning"
    api_key: str = Field(min_length=1, max_length=400)
    model: str = Field(default="", max_length=120)
    base_url: str = Field(default="", max_length=300)
    # Optional extra request headers for OpenAI-compatible endpoints
    # (for example an Azure api-key header or OpenRouter attribution headers).
    extra_headers: dict[str, str] | None = None


class ProviderTest(BaseModel):
    provider: Literal["gemini", "openai", "anthropic", "custom"]
    purpose: Literal["planning", "vision"] = "planning"
    api_key: str | None = None
    model: str = Field(default="", max_length=120)
    base_url: str = Field(default="", max_length=300)
    extra_headers: dict[str, str] | None = None


class ProviderOut(BaseModel):
    provider: str
    purpose: str
    label: str
    model: str
    base_url: str
    masked_key: str
    has_headers: bool = False
    header_names: list[str] = []
    last_test_at: str | None = None
    last_test_ok: bool | None = None
    last_test_message: str = ""
    updated_at: str
