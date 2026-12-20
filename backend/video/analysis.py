"""Media analysis for smart cuts: silence, scenes, black frames, energy, shot hashes.

Everything is computed by FFmpeg from the real file and cached per asset, so a
proposal can be reviewed and re-applied without re-analysing. Scene detection
uses FFmpeg's scene score rather than OpenCV, which keeps the Windows install
light (no extra native dependency).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from ..config import SETTINGS
from .analyzer import ffmpeg_path, probe

SILENCE_START = re.compile(r"silence_start:\s*(-?[0-9.]+)")
SILENCE_END = re.compile(r"silence_end:\s*(-?[0-9.]+)")
PTS_TIME = re.compile(r"pts_time:\s*([0-9.]+)")
BLACK_START = re.compile(r"black_start:\s*([0-9.]+)")
BLACK_END = re.compile(r"black_end:\s*([0-9.]+)")


class AnalysisError(RuntimeError):
    """FFmpeg could not analyse the file."""


def _run(args: list[str]) -> str:
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise AnalysisError("FFmpeg was not found, so media analysis cannot run.")
    proc = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise AnalysisError((proc.stderr or "").strip()[-400:] or "FFmpeg analysis failed.")
    return proc.stderr or ""


def detect_silences(path: Path, threshold_db: float = -35.0, min_silence: float = 0.45, duration: float = 0.0) -> list[dict]:
    log = _run(["-i", str(path), "-af", f"silencedetect=noise={threshold_db}dB:d={min_silence}", "-f", "null", "-"])
    ranges: list[dict] = []
    open_start: float | None = None
    for line in log.splitlines():
        match = SILENCE_START.search(line)
        if match:
            open_start = max(0.0, float(match.group(1)))
            continue
        match = SILENCE_END.search(line)
        if match and open_start is not None:
            end = float(match.group(1))
            if duration:
                end = min(end, duration)
            if end > open_start:
                ranges.append({"start": round(open_start, 3), "end": round(end, 3)})
            open_start = None
    if open_start is not None and duration and duration - open_start > 0.01:
        ranges.append({"start": round(open_start, 3), "end": round(duration, 3)})
    return ranges


def detect_black(path: Path, min_duration: float = 0.15, threshold: float = 0.10) -> list[dict]:
    log = _run(["-i", str(path), "-vf", f"blackdetect=d={min_duration}:pix_th={threshold}", "-f", "null", "-"])
    ranges: list[dict] = []
    for line in log.splitlines():
        start_match = BLACK_START.search(line)
        if not start_match:
            continue
        start = float(start_match.group(1))
        end_match = BLACK_END.search(line)  # blackdetect prints start and end on the same line
        if not end_match:
            continue
        end = float(end_match.group(1))
        if end > start:
            ranges.append({"start": round(start, 3), "end": round(end, 3)})
    return ranges


def detect_scenes(path: Path, threshold: float = 0.30, duration: float = 0.0) -> list[dict]:
    log = _run(
        [
            "-i", str(path),
            "-filter_complex", f"select='gt(scene,{threshold})',metadata=print",
            "-f", "null", "-",
        ]
    )
    times = sorted({round(float(value), 3) for value in PTS_TIME.findall(log) if float(value) > 0.05})
    if duration and (not times or times[-1] < duration - 0.05):
        times.append(round(duration, 3))
    scenes: list[dict] = []
    previous = 0.0
    for moment in times:
        if moment - previous < 0.3:
            continue
        scenes.append({"start": round(previous, 3), "end": round(moment, 3)})
        previous = moment
    if duration and previous < duration - 0.05:
        scenes.append({"start": round(previous, 3), "end": round(duration, 3)})
    return scenes


def energy_per_second(path: Path, window: float = 0.5) -> list[float]:
    """Real loudness envelope, 0..1, from the decoded audio."""
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        return []
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True,
    )
    if proc.returncode != 0 or not proc.stdout:
        return []
    samples = memoryview(proc.stdout).cast("h")
    size = max(1, int(8000 * window))
    values: list[float] = []
    for start in range(0, len(samples), size):
        chunk = samples[start : start + size]
        if not chunk:
            continue
        total = sum(value * value for value in chunk) / len(chunk)
        values.append(min(1.0, (total ** 0.5) / 32768.0 * 4))
    return [round(value, 3) for value in values]


def frame_hash(path: Path, at: float) -> str:
    """A small average hash of one frame, used to spot repeated shots."""
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        return ""
    proc = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-nostdin", "-ss", f"{max(0.0, at):.3f}", "-i", str(path),
            "-frames:v", "1", "-vf", "scale=9:8,format=gray", "-f", "rawvideo", "-",
        ],
        capture_output=True,
    )
    data = proc.stdout or b""
    if len(data) < 72:
        return ""
    pixels = list(data[:72])
    average = sum(pixels) / len(pixels)
    bits = "".join("1" if pixel >= average else "0" for pixel in pixels)
    return f"{int(bits, 2):018x}"


def analyse(path: Path, silence_threshold: float = -35.0, min_silence: float = 0.45) -> dict[str, Any]:
    info = probe(path)
    duration = info["duration"]
    scenes = detect_scenes(path, duration=duration)
    return {
        "duration": round(duration, 3),
        "width": info["width"],
        "height": info["height"],
        "has_audio": info["has_audio"],
        "silences": detect_silences(path, silence_threshold, min_silence, duration),
        "black": detect_black(path),
        "scenes": scenes,
        "scene_hashes": [{"start": scene["start"], "hash": frame_hash(path, scene["start"] + 0.1)} for scene in scenes],
        "energy": energy_per_second(path),
        "analysed_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
    }


def cache_path(asset_id: str) -> Path:
    folder = SETTINGS.storage_dir / "analysis"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{asset_id}.json"


def get_analysis(asset_id: str, path: Path, refresh: bool = False, silence_threshold: float = -35.0, min_silence: float = 0.45) -> dict[str, Any]:
    target = cache_path(asset_id)
    if not refresh and target.exists():
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if data.get("silences") is not None and data.get("scenes") is not None:
                return data
        except Exception:
            pass
    data = analyse(path, silence_threshold, min_silence)
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def read_cached(asset_id: str) -> dict[str, Any] | None:
    """Analysis already on disk, or None. Never runs FFmpeg."""
    target = cache_path(asset_id)
    if not target.exists():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if data.get("scenes") is not None else None


def analyse_assets(assets: dict[str, Any], refresh: bool = False) -> dict[str, dict]:
    """Analysis for every video in a project. Failures are reported per asset, not fatal."""
    result: dict[str, dict] = {}
    for asset_id, asset in assets.items():
        try:
            result[asset_id] = get_analysis(asset_id, asset.path, refresh=refresh)
        except Exception as exc:  # one unreadable file must not stop the rest
            result[asset_id] = {"error": str(exc), "duration": asset.duration, "silences": [], "scenes": [], "black": [], "energy": []}
    return result


def summarise(analysis: dict[str, dict]) -> str:
    """Short facts for the assistant prompt and the UI."""
    lines = []
    for asset_id, data in analysis.items():
        if data.get("error"):
            lines.append(f"- {asset_id}: analysis failed ({data['error'][:120]})")
            continue
        lines.append(
            f"- {asset_id}: {len(data.get('silences', []))} silences, {len(data.get('scenes', []))} scenes, "
            f"{len(data.get('black', []))} black stretches, {data.get('duration', 0):.1f}s"
        )
    return "\n".join(lines)
