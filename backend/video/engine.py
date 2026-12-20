"""The FFmpeg editing engine: trim, speed, volume, merge and convert.

Nothing here touches the uploaded file. Every run writes a new file into
storage/exports and reports real progress from FFmpeg's own output.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .analyzer import ffmpeg_path
from .editmodel import QUALITY_CRF, QUALITY_VP9_CRF, EditState, Segment

ProgressFn = Callable[[float, str], None]
OUT_TIME = re.compile(r"out_time_us=(\d+)")


class EngineError(RuntimeError):
    """FFmpeg failed. The message carries the tail of its log for the user."""


class Cancelled(RuntimeError):
    """The user stopped the export."""


@dataclass
class Asset:
    id: str
    path: Path
    duration: float
    has_audio: bool
    width: int
    height: int


def _atempo_chain(speed: float) -> list[str]:
    if abs(speed - 1.0) < 1e-3:
        return []
    chain: list[str] = []
    remaining = speed
    while remaining > 2.0:
        chain.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        chain.append("atempo=0.5")
        remaining /= 0.5
    chain.append(f"atempo={remaining:.4f}")
    return chain


def _filter_path(path: Path) -> str:
    """A path FFmpeg's filter syntax accepts on Windows and POSIX."""
    return str(path).replace("\\", "/").replace(":", "\\:")


def build_command(
    segments: list[Segment],
    assets: dict[str, Asset],
    state: EditState,
    out_path: Path,
    subtitle_path: Path | None = None,
    fonts_dir: Path | None = None,
    music: Asset | None = None,
) -> tuple[list[str], float]:
    """Turn the edit list into one ffmpeg command. Returns (args, expected duration)."""
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise EngineError(
            "FFmpeg was not found. Install FFmpeg and put it on PATH, or set WESAM_FFMPEG in .env."
        )

    first = assets[segments[0].asset_id]
    width, height = state.target_size(first.width, first.height)
    fps = state.export.fps

    inputs: list[str] = []
    input_index: dict[str, int] = {}
    for segment in segments:
        if segment.asset_id in input_index:
            continue
        input_index[segment.asset_id] = len(input_index)
        inputs += ["-i", str(assets[segment.asset_id].path)]

    # One silent stereo source is shared by every clip that has no audio.
    silent_index = None
    if any(not assets[s.asset_id].has_audio for s in segments):
        silent_index = len(input_index)
        inputs += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]

    parts: list[str] = []
    expected = 0.0
    for i, segment in enumerate(segments):
        asset = assets[segment.asset_id]
        start = max(0.0, segment.start)
        end = segment.resolved_end(asset.duration)
        if end - start < 0.01:
            raise EngineError(f"Clip {i + 1} is empty after trimming ({start:.2f}s to {end:.2f}s).")
        out_duration = (end - start) / segment.speed
        expected += out_duration

        if state.export.fit == "crop":
            framing = (
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height}"
            )
        else:
            framing = (
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
            )
        fade = ""
        if segment.transition == "fade" and segment.transition_duration > 0:
            fade = f",fade=t=in:st=0:d={segment.transition_duration:.2f}"
        parts.append(
            f"[{input_index[segment.asset_id]}:v]"
            f"trim=start={start:.3f}:end={end:.3f},setpts=(PTS-STARTPTS)/{segment.speed:.4f},"
            f"fps={fps},{framing},setsar=1,format=yuv420p{fade}[v{i}]"
        )
        audio_source = f"{input_index[segment.asset_id]}:a" if asset.has_audio else f"{silent_index}:a"
        if asset.has_audio:
            audio_chain = [
                f"atrim=start={start:.3f}:end={end:.3f}",
                "asetpts=PTS-STARTPTS",
                *_atempo_chain(segment.speed),
                f"volume={segment.volume:.3f}",
            ]
        else:
            audio_chain = [
                f"atrim=start=0:end={out_duration:.3f}",
                "asetpts=PTS-STARTPTS",
                f"volume={segment.volume:.3f}",
            ]
        if segment.transition == "fade" and segment.transition_duration > 0:
            audio_chain.append(f"afade=t=in:st=0:d={segment.transition_duration:.2f}")
        if state.audio.denoise:
            audio_chain.append(f"afftdn=nr={state.audio.denoise_strength}:nf=-25")
        audio_chain += ["aresample=48000", "aformat=sample_fmts=fltp:channel_layouts=stereo"]
        parts.append(f"[{audio_source}]" + ",".join(audio_chain) + f"[a{i}]")

    if len(segments) == 1:
        v_label, a_label = "[v0]", "[a0]"
    else:
        joined = "".join(f"[v{i}][a{i}]" for i in range(len(segments)))
        parts.append(f"{joined}concat=n={len(segments)}:v=1:a=1[cv][ca]")
        v_label, a_label = "[cv]", "[ca]"

    audio_label = a_label
    if state.audio.normalize:
        parts.append(f"{audio_label}loudnorm=I=-16:TP=-1.5:LRA=11[anorm]")
        audio_label = "[anorm]"

    if music is not None:
        music_index = len(input_index) + (1 if silent_index is not None else 0)
        inputs += ["-stream_loop", "-1", "-i", str(music.path)]
        music_chain = [
            f"atrim=start=0:end={expected:.3f}",
            "asetpts=PTS-STARTPTS",
            f"volume={state.audio.music_volume:.3f}",
        ]
        if state.audio.music_fade_in > 0:
            music_chain.append(f"afade=t=in:st=0:d={state.audio.music_fade_in:.2f}")
        if state.audio.music_fade_out > 0 and expected > state.audio.music_fade_out:
            fade_start = expected - state.audio.music_fade_out
            music_chain.append(f"afade=t=out:st={fade_start:.2f}:d={state.audio.music_fade_out:.2f}")
        music_chain += ["aresample=48000", "aformat=sample_fmts=fltp:channel_layouts=stereo"]
        parts.append(f"[{music_index}:a]" + ",".join(music_chain) + "[music]")
        if state.audio.music_ducking:
            parts.append(f"{audio_label}asplit=2[main1][main2]")
            parts.append("[main2][music]sidechaincompress=threshold=0.03:ratio=8:attack=5:release=350[duck]")
            parts.append("[main1][duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]")
        else:
            parts.append(f"{audio_label}[music]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]")
        audio_label = "[aout]"

    if subtitle_path is not None:
        options = f"filename='{_filter_path(subtitle_path)}'"
        if fonts_dir is not None:
            options += f":fontsdir='{_filter_path(fonts_dir)}'"
        parts.append(f"{v_label}subtitles={options}[vsub]")
        v_label = "[vsub]"

    filter_complex = ";".join(parts)

    if state.export.format == "webm":
        codec = ["-c:v", "libvpx-vp9", "-crf", str(QUALITY_VP9_CRF[state.export.quality]),
                 "-b:v", "0", "-row-mt", "1", "-cpu-used", "4", "-deadline", "good",
                 "-c:a", "libopus", "-b:a", "128k"]
    else:
        codec = ["-c:v", "libx264", "-crf", str(QUALITY_CRF[state.export.quality]),
                 "-preset", "veryfast", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "192k"]
    if state.export.format in {"mp4", "mov"}:
        codec += ["-movflags", "+faststart"]

    args = [
        ffmpeg, "-hide_banner", "-nostdin", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", v_label,
        "-map", audio_label,
        *codec,
        "-r", str(fps),
        str(out_path),
    ]
    return args, expected


def run_export(
    segments: list[Segment],
    assets: dict[str, Asset],
    state: EditState,
    out_path: Path,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
    subtitle_path: Path | None = None,
    fonts_dir: Path | None = None,
    music: Asset | None = None,
) -> float:
    """Render the edit list. Returns the expected duration of the result.

    FFmpeg writes its log to a temporary file (a pipe can fill up and deadlock a
    slow encode) and its machine-readable progress to stdout, which is where the
    real percentage comes from. A watcher thread kills the process the moment the
    user cancels, so stopping an export is immediate.
    """
    args, expected = build_command(segments, assets, state, out_path, subtitle_path, fonts_dir, music)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    log_file = tempfile.NamedTemporaryFile(
        "w+", suffix=".log", dir=str(out_path.parent), delete=False, encoding="utf-8", errors="replace"
    )
    log_path = Path(log_file.name)

    process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=log_file, text=True)
    assert process.stdout is not None

    def watchdog() -> None:
        while process.poll() is None:
            if cancel is not None and cancel.wait(0.2):
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                return

    watcher = threading.Thread(target=watchdog, daemon=True)
    watcher.start()

    try:
        for line in process.stdout:
            match = OUT_TIME.search(line)
            if match and progress and expected > 0:
                seconds = int(match.group(1)) / 1_000_000
                progress(min(0.99, seconds / expected), "rendering")
        code = process.wait()
    finally:
        if process.poll() is None:
            process.kill()

    log_file.flush()
    log_file.close()
    try:
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        log_text = ""

    if cancel is not None and cancel.is_set():
        out_path.unlink(missing_ok=True)
        log_path.unlink(missing_ok=True)
        raise Cancelled("Export cancelled")

    if code != 0:
        tail = "\n".join(log_text.strip().splitlines()[-14:])
        out_path.unlink(missing_ok=True)
        log_path.unlink(missing_ok=True)
        raise EngineError(f"FFmpeg failed (exit {code}):\n{tail}")

    if not out_path.exists() or out_path.stat().st_size == 0:
        raise EngineError("FFmpeg finished but produced no file. Check the source media.")

    log_path.unlink(missing_ok=True)
    if progress:
        progress(1.0, "done")
    return expected


def probe_duration(path: Path) -> float:
    from .analyzer import probe

    try:
        return float(probe(path)["duration"])
    except Exception:
        return 0.0
