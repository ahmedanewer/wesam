"""The edit document: an ordered list of clips plus export settings.

Phase 2 executes this list with FFmpeg. Phase 6 will draw it as a timeline; the
model is the same, so the engine never has to change.
"""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Resolution = Literal["source", "720p", "1080p", "1440p", "4k"]
Aspect = Literal["source", "16:9", "9:16", "1:1", "4:5"]
Quality = Literal["standard", "high", "maximum"]
Container = Literal["mp4", "mov", "webm"]

ASPECT_RATIOS = {"16:9": 16 / 9, "9:16": 9 / 16, "1:1": 1.0, "4:5": 4 / 5}
RESOLUTION_HEIGHTS = {"720p": 720, "1080p": 1080, "1440p": 1440, "4k": 2160}
QUALITY_CRF = {"standard": 26, "high": 21, "maximum": 16}
QUALITY_VP9_CRF = {"standard": 34, "high": 30, "maximum": 24}


def new_segment_id() -> str:
    return f"seg_{uuid.uuid4().hex[:10]}"


class Segment(BaseModel):
    """One clip on the edit list, in source seconds."""

    id: str = Field(default_factory=new_segment_id)
    asset_id: str
    start: float = Field(default=0.0, ge=0.0)
    end: float | None = None  # None means "to the end of the asset"
    speed: float = Field(default=1.0, ge=0.25, le=4.0)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    transition: Literal["none", "fade"] = "none"
    transition_duration: float = Field(default=0.5, ge=0.0, le=3.0)

    def resolved_end(self, asset_duration: float) -> float:
        if self.end is None:
            return asset_duration
        return min(self.end, asset_duration)

    def source_duration(self, asset_duration: float) -> float:
        return max(0.0, self.resolved_end(asset_duration) - self.start)

    def output_duration(self, asset_duration: float) -> float:
        return self.source_duration(asset_duration) / max(0.01, self.speed)


class ExportSettings(BaseModel):
    format: Container = "mp4"
    resolution: Resolution = "source"
    aspect: Aspect = "source"
    fps: int = 30
    quality: Quality = "high"
    burn_captions: bool = False
    fit: Literal["pad", "crop"] = "pad"  # pad adds bars, crop fills the frame

    @field_validator("fps")
    @classmethod
    def _fps_allowed(cls, value: int) -> int:
        if value not in (24, 25, 30, 60):
            raise ValueError("fps must be 24, 25, 30 or 60")
        return value


class AudioSettings(BaseModel):
    """The audio studio: cleanup on the clips, plus one music bed with ducking."""

    denoise: bool = False
    denoise_strength: int = Field(default=12, ge=1, le=40)
    normalize: bool = False
    music_asset_id: str | None = None
    music_volume: float = Field(default=0.22, ge=0.0, le=1.5)
    music_ducking: bool = True
    music_fade_in: float = Field(default=0.8, ge=0.0, le=10.0)
    music_fade_out: float = Field(default=1.4, ge=0.0, le=10.0)


class TextOverlay(BaseModel):
    """Text on the timeline, rendered into the export as a subtitle event."""

    id: str = Field(default_factory=lambda: f"ovl_{uuid.uuid4().hex[:8]}")
    text: str = Field(default="", max_length=400)
    start: float = Field(default=0.0, ge=0.0)
    end: float = Field(default=3.0, ge=0.0)
    position: Literal["bottom", "middle", "top"] = "top"
    size: int = Field(default=56, ge=12, le=160)
    color: str = "#FFFFFF"
    background: bool = True


class EditState(BaseModel):
    version: int = 1
    segments: list[Segment] = Field(default_factory=list)
    export: ExportSettings = Field(default_factory=ExportSettings)
    audio: AudioSettings = Field(default_factory=AudioSettings)
    overlays: list[TextOverlay] = Field(default_factory=list)

    def total_duration(self, durations: dict[str, float]) -> float:
        return round(sum(s.output_duration(durations.get(s.asset_id, 0.0)) for s in self.segments), 3)

    def target_size(self, source_width: int, source_height: int) -> tuple[int, int]:
        """Output width and height for the chosen resolution and aspect."""
        height = RESOLUTION_HEIGHTS.get(self.export.resolution) or max(2, source_height or 720)
        if self.export.aspect == "source":
            ratio = (source_width / source_height) if source_width and source_height else 16 / 9
        else:
            ratio = ASPECT_RATIOS[self.export.aspect]
        width = int(round(height * ratio / 2) * 2)
        height = int(round(height / 2) * 2)
        return max(2, width), max(2, height)

    def estimated_bytes(self, durations: dict[str, float], source_width: int, source_height: int) -> int:
        """Rough size estimate from the output resolution. Labelled as an estimate in the UI."""
        duration = self.total_duration(durations)
        width, height = self.target_size(source_width, source_height)
        pixels = width * height
        # bits per pixel per second, tuned for the quality presets
        bpp = {"standard": 0.055, "high": 0.085, "maximum": 0.14}[self.export.quality]
        video_bps = pixels * self.export.fps * bpp * 0.06
        audio_bps = 160_000
        return int((video_bps + audio_bps) * duration / 8)
