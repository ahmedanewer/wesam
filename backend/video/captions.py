"""Captions: real transcription, editable cues, SRT/VTT/ASS output.

Transcription uses faster-whisper on the machine itself. Nothing is sent
anywhere. The cue list is plain data the user can edit, and the same cues feed
the SRT download and the burned-in subtitles in an export.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable, Iterable, Literal

from pydantic import BaseModel, Field, field_validator


class CaptionError(Exception):
    """Something the user can read and act on."""


class Word(BaseModel):
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    text: str = ""


class Cue(BaseModel):
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    text: str = ""

    @field_validator("text")
    @classmethod
    def _clean(cls, value: str) -> str:
        return " ".join(value.split())

    def clipped(self, duration: float) -> "Cue":
        return Cue(start=min(self.start, duration), end=min(self.end, duration), text=self.text)


class CaptionStyle(BaseModel):
    font: str = "Almarai"
    size: int = Field(default=44, ge=12, le=160)
    color: str = "#FFFFFF"
    outline_color: str = "#000000"
    outline: float = Field(default=2.2, ge=0.0, le=8.0)
    shadow: float = Field(default=0.8, ge=0.0, le=8.0)
    bold: bool = True
    position: Literal["bottom", "middle", "top"] = "bottom"
    margin_v: int = Field(default=64, ge=0, le=600)
    background: bool = False


class CaptionTrack(BaseModel):
    language: str = "ar"
    model: str = ""
    source_asset_id: str | None = None
    created_at: str = ""
    cues: list[Cue] = Field(default_factory=list)
    style: CaptionStyle = Field(default_factory=CaptionStyle)

    def sorted_cues(self) -> list[Cue]:
        return sorted(self.cues, key=lambda cue: (cue.start, cue.end))

    def plain_text(self) -> str:
        return "\n".join(cue.text for cue in self.sorted_cues() if cue.text)


# ---------- transcription ----------


def transcription_available() -> tuple[bool, str]:
    """Whether faster-whisper can run here, with a reason when it cannot."""
    try:
        import faster_whisper  # noqa: F401
    except Exception as exc:
        return False, (
            "Transcription needs the faster-whisper package. Install it with "
            f"'pip install faster-whisper' and restart Wesam. ({type(exc).__name__}: {exc})"
        )
    return True, ""


def transcribe(
    path: Path,
    model_name: str = "base",
    language: str | None = None,
    duration: float = 0.0,
    progress: Callable[[float, str], None] | None = None,
    cancel: Any | None = None,
) -> CaptionTrack:
    """Transcribe a media file on this machine. Raises CaptionError with the real reason."""
    ok, reason = transcription_available()
    if not ok:
        raise CaptionError(reason)
    if not Path(path).exists():
        raise CaptionError(f"The file is not on disk any more: {path}")

    from faster_whisper import WhisperModel

    if progress:
        progress(0.02, f"loading the {model_name} model")
    try:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    except Exception as exc:
        raise CaptionError(
            f"Could not load the Whisper model '{model_name}'. The first run downloads it, so check the "
            f"connection, or try a smaller model. ({type(exc).__name__}: {exc})"
        ) from exc

    if progress:
        progress(0.08, "listening")
    try:
        segments, info = model.transcribe(
            str(path),
            language=language or None,
            vad_filter=True,
            word_timestamps=True,
            beam_size=5,
        )
        cues: list[Cue] = []
        for segment in segments:
            if cancel is not None and cancel.is_set():
                raise CaptionError("Transcription cancelled.")
            text = (segment.text or "").strip()
            if text:
                cues.append(Cue(start=round(float(segment.start), 3), end=round(float(segment.end), 3), text=text))
            if progress and duration > 0:
                progress(min(0.95, 0.08 + 0.87 * (float(segment.end) / duration)), f"{len(cues)} lines")
    except CaptionError:
        raise
    except Exception as exc:
        raise CaptionError(f"Transcription failed: {type(exc).__name__}: {exc}") from exc

    if not cues:
        raise CaptionError("No speech was found in this file. Check that the clip has audio and is not silent.")

    return CaptionTrack(
        language=getattr(info, "language", None) or (language or "ar"),
        model=model_name,
        cues=cues,
        style=CaptionStyle(),
    )


# ---------- text formats ----------


def _clock(seconds: float, sep: str = ",") -> str:
    total = max(0.0, float(seconds))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = int(total % 60)
    millis = int(round((total - math.floor(total)) * 1000))
    if millis == 1000:
        secs, millis = secs + 1, 0
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{millis:03d}"


def _ass_clock(seconds: float) -> str:
    total = max(0.0, float(seconds))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60
    return f"{hours:d}:{minutes:02d}:{secs:05.2f}"


def to_srt(track: CaptionTrack) -> str:
    lines: list[str] = []
    for index, cue in enumerate(track.sorted_cues(), start=1):
        lines.append(str(index))
        lines.append(f"{_clock(cue.start)} --> {_clock(cue.end)}")
        lines.append(cue.text)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def to_vtt(track: CaptionTrack) -> str:
    lines = ["WEBVTT", ""]
    for cue in track.sorted_cues():
        lines.append(f"{_clock(cue.start, '.')} --> {_clock(cue.end, '.')}")
        lines.append(cue.text)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _ass_color(value: str) -> str:
    """#RRGGBB to ASS &HAABBGGRR (opaque)."""
    text = value.strip().lstrip("#")
    if len(text) == 3:
        text = "".join(char * 2 for char in text)
    if len(text) != 6:
        text = "FFFFFF"
    red, green, blue = text[0:2], text[2:4], text[4:6]
    return f"&H00{blue}{green}{red}".upper()


def _overlay_events(overlays: list[dict] | None, width: int, height: int) -> list[str]:
    """Text overlays as ASS events, each with its own size, colour and corner."""
    if not overlays:
        return []
    scale = max(0.35, height / 1080.0)
    alignment = {"bottom": 2, "middle": 5, "top": 8}
    lines: list[str] = []
    for overlay in overlays:
        text = str(overlay.get("text") or "").strip()
        if not text:
            continue
        start = float(overlay.get("start") or 0.0)
        end = float(overlay.get("end") or start + 1.0)
        if end <= start:
            continue
        size = max(12, int(round(float(overlay.get("size") or 56) * scale)))
        colour = _ass_color(str(overlay.get("color") or "#FFFFFF"))
        position = alignment.get(str(overlay.get("position") or "top"), 8)
        box = 3 if overlay.get("background") else 1
        text = text.replace("\n", "\\N")
        lines.append(
            f"Dialogue: 0,{_ass_clock(start)},{_ass_clock(end)},Wesam,,0,0,0,,"
            f"{{\\fs{size}\\c{colour}\\an{position}\\bord{2 if box == 1 else 3}}}{text}"
        )
    return lines


def to_ass(track: CaptionTrack, width: int = 1920, height: int = 1080, overlays: list[dict] | None = None) -> str:
    """SubStation Alpha subtitles, sized to the output frame so text scales with it."""
    style = track.style
    scale = max(0.35, height / 1080.0)
    font_size = max(12, int(round(style.size * scale)))
    outline = max(0.0, style.outline * scale)
    shadow = max(0.0, style.shadow * scale)
    margin_v = int(round(style.margin_v * scale))
    alignment = {"bottom": 2, "middle": 5, "top": 8}[style.position]
    bold = -1 if style.bold else 0
    border_style = 3 if style.background else 1
    back_colour = "&H80000000" if style.background else "&H00000000"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Wesam,{style.font},{font_size},{_ass_color(style.color)},&H000000FF,{_ass_color(style.outline_color)},{back_colour},{bold},0,0,0,100,100,0,0,{border_style},{outline:.1f},{shadow:.1f},{alignment},80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for cue in track.sorted_cues():
        text = cue.text.replace("\n", "\\N")
        lines.append(
            f"Dialogue: 0,{_ass_clock(cue.start)},{_ass_clock(cue.end)},Wesam,,0,0,0,,{text}"
        )
    lines.extend(_overlay_events(overlays, width, height))
    return "\n".join(lines) + "\n"


def write_ass(path: Path, track: CaptionTrack, width: int, height: int, overlays: list[dict] | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_ass(track, width, height, overlays), encoding="utf-8")
    return path


def write_srt(path: Path, track: CaptionTrack) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_srt(track), encoding="utf-8")
    return path


def from_dict(data: dict[str, Any]) -> CaptionTrack:
    return CaptionTrack.model_validate(data)


def summarise(track: CaptionTrack) -> dict[str, Any]:
    cues = track.sorted_cues()
    return {
        "language": track.language,
        "model": track.model,
        "cues": len(cues),
        "characters": sum(len(cue.text) for cue in cues),
        "first": cues[0].start if cues else None,
        "last": cues[-1].end if cues else None,
    }
