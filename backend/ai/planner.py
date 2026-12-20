"""Turn a plain-language instruction into a validated editing plan.

The model only ever answers with JSON that names allow-listed operations. The
plan is validated against the real project here, shown to the user, and applied
only when they approve it.
"""

from __future__ import annotations

from typing import Any

from ..video.editmodel import EditState
from ..video.engine import Asset
from . import provider_manager
from .operations import ALLOWED, catalog

PLAN_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "operations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": sorted(ALLOWED)},
                    "asset_id": {"type": "string"},
                    "segment_id": {"type": "string"},
                    "start": {"type": "number"},
                    "end": {"type": "number"},
                    "at": {"type": "number"},
                    "speed": {"type": "number"},
                    "volume": {"type": "number"},
                    "order": {"type": "array", "items": {"type": "string"}},
                    "position": {"type": "integer"},
                    "format": {"type": "string"},
                    "resolution": {"type": "string"},
                    "aspect": {"type": "string"},
                    "fps": {"type": "integer"},
                    "quality": {"type": "string"},
                },
                "required": ["type"],
            },
        },
    },
    "required": ["summary", "operations"],
}

OPERATION_DOCS = """\
- add_clip       {asset_id, start, end, position?}     add a clip from a project video
- trim_clip      {segment_id, start?, end?}            change a clip's in/out (source seconds)
- split_clip     {segment_id, at}                      split a clip at a source time
- delete_clip    {segment_id}                          remove a clip
- reorder_clips  {order: [segment_id, ...]}            must list every clip exactly once
- set_speed      {segment_id or null, speed 0.25-4}    null means every clip
- set_volume     {segment_id or null, volume 0-2}      null means every clip
- clear_edit     {}                                    empty the edit list
- set_export     {format?, resolution?, aspect?, fps?, quality?}
                 format mp4|mov|webm, resolution source|720p|1080p|1440p|4k,
                 aspect source|16:9|9:16|1:1|4:5, fps 24|25|30|60,
                 quality standard|high|maximum
- remove_silences      {segment_id?, padding?}    cut the quiet parts out of the audio
- remove_black_frames  {segment_id?}              cut stretches that are completely black
- remove_repeated_shots {segment_id?, similarity?} drop shots that repeat an earlier shot
- keep_highlights      {target_duration, segment_id?}  keep only the strongest moments, about N seconds
- split_at_scenes      {segment_id}               split a clip at its scene changes"""

SYSTEM = f"""You are the editing assistant inside Wesam, a video editor that runs on the user's own machine.

You never write code and you never touch files. You answer with one JSON object:
{{"summary": "<one or two sentences in the user's language>", "operations": [ ... ]}}

Allowed operations (nothing else is accepted):
{OPERATION_DOCS}

Hard rules:
- Use only the ids that appear in the project facts. Never invent an id.
- Times are seconds inside the source video, never timeline seconds.
- Do only what the instruction asks. Keep the plan short: usually one to four operations.
- You cannot see or hear the media yourself, but Wesam measures it with FFmpeg: remove_silences, remove_black_frames,
  remove_repeated_shots, keep_highlights and split_at_scenes all read real measurements, so use them for requests about
  silence, quiet parts, dead air, black screens, repeated shots, highlights, best moments, or cutting on scene changes.
  Never invent times for those operations; they need no times.
- You cannot do captions, subtitles, music, transitions, colour grades or faces yet.
  If the instruction needs one of those, return an empty operations list and say plainly in "summary" what you cannot do and what you can do instead.
- If the instruction is ambiguous, pick the most reasonable reading and mention the assumption in "summary".
- Write "summary" in the language of the instruction (Arabic for Arabic, English for English).
"""


def _seconds(value: float) -> str:
    return f"{value:.2f}s"


def build_prompt(
    project: dict[str, Any],
    state: EditState,
    assets: dict[str, Asset],
    instruction: str,
    analysis: dict[str, dict] | None = None,
) -> tuple[str, str]:
    durations = {asset_id: asset.duration for asset_id, asset in assets.items()}
    names = {row["id"]: row["original_name"] for row in project.get("assets", [])}

    video_lines = []
    for asset in assets.values():
        video_lines.append(
            f"- {asset.id} | {names.get(asset.id, asset.path.name)} | {_seconds(asset.duration)} | "
            f"{asset.width}x{asset.height} | audio: {'yes' if asset.has_audio else 'no'}"
        )
    if not video_lines:
        video_lines.append("- (no videos uploaded yet)")

    segment_lines = []
    for index, segment in enumerate(state.segments, start=1):
        asset = assets.get(segment.asset_id)
        end = segment.resolved_end(asset.duration) if asset else (segment.end or 0)
        segment_lines.append(
            f"{index}. id={segment.id} | {names.get(segment.asset_id, 'missing')} | "
            f"in {_seconds(segment.start)} out {_seconds(end)} | speed {segment.speed} | volume {segment.volume} | "
            f"timeline {_seconds(segment.output_duration(asset.duration) if asset else 0)}"
        )
    if not segment_lines:
        segment_lines.append("(empty)")

    if analysis:
        analysis_lines = []
        for asset_id, data in analysis.items():
            if data.get("error"):
                analysis_lines.append(f"- {names.get(asset_id, asset_id)}: measurement failed ({data['error'][:120]})")
                continue
            silences = data.get("silences") or []
            silence_seconds = sum(float(row.get("duration") or 0.0) for row in silences)
            analysis_lines.append(
                f"- {names.get(asset_id, asset_id)}: {len(silences)} silences ({silence_seconds:.1f}s total), "
                f"{len(data.get('scenes') or [])} scenes, {len(data.get('black') or [])} black stretches"
            )
        analysis_block = "\n".join(analysis_lines)
    else:
        analysis_block = "(not measured yet - Wesam measures the media when the plan is applied)"

    export = state.export
    user = f"""PROJECT
name: {project['name']}
type: {project['project_type']}
project aspect: {project['aspect']}
language: {project['language']}

VIDEOS (id | name | duration | size | audio)
{chr(10).join(video_lines)}

EDIT LIST (in order)
{chr(10).join(segment_lines)}
timeline total: {_seconds(state.total_duration(durations))}

MEDIA ANALYSIS (measured from the files)
{analysis_block}

EXPORT SETTINGS
format {export.format} | resolution {export.resolution} | aspect {export.aspect} | fps {export.fps} | quality {export.quality}

EXAMPLES OF GOOD PLANS
instruction: "خلي الفيديو عمودي وخليه 30 ثانية"
answer: {{"summary": "سأجعل المقاس 9:16 وأقصّر المقطع الأول ليساوي ثلاثين ثانية.", "operations": [{{"type": "set_export", "aspect": "9:16"}}, {{"type": "trim_clip", "segment_id": "SEG", "end": 30}}]}}

instruction: "make the second clip twice as fast and quieter"
answer: {{"summary": "I will double the speed of the second clip and lower its volume to 0.5.", "operations": [{{"type": "set_speed", "segment_id": "SEG2", "speed": 2}}, {{"type": "set_volume", "segment_id": "SEG2", "volume": 0.5}}]}}

instruction: "شيل السكات من الفيديو"
answer: {{"summary": "هشيل أجزاء السكات من كل المقاطع، وده بيتقاس من الصوت الحقيقي.", "operations": [{{"type": "remove_silences"}}]}}

instruction: "make a 30 second highlight reel"
answer: {{"summary": "I will keep about 30 seconds of the strongest moments and drop the rest.", "operations": [{{"type": "keep_highlights", "target_duration": 30}}]}}

INSTRUCTION
{instruction.strip()}
"""
    return SYSTEM, user


def run_plan(
    instruction: str,
    project: dict[str, Any],
    state: EditState,
    assets: dict[str, Asset],
    provider_row: dict[str, Any],
    api_key: str,
    extra_headers: dict[str, str] | None = None,
    analysis: dict[str, dict] | None = None,
) -> dict[str, Any]:
    """Ask the configured provider for a plan. Raises GenerationError with the real message."""
    system, user = build_prompt(project, state, assets, instruction, analysis)
    raw = provider_manager.generate_json(
        provider=provider_row["provider"],
        api_key=api_key,
        model=provider_row["model"],
        system=system,
        user=user,
        schema=PLAN_SCHEMA,
        base_url=provider_row["base_url"],
        extra=extra_headers or None,
    )
    if not isinstance(raw, dict):
        raise provider_manager.GenerationError("The model did not return a JSON object.")
    summary = raw.get("summary")
    operations = raw.get("operations")
    if not isinstance(summary, str):
        raise provider_manager.GenerationError("The plan has no summary.")
    if not isinstance(operations, list):
        raise provider_manager.GenerationError("The plan has no operations list.")
    return {
        "summary": summary.strip(),
        "operations": operations,
        "provider": provider_row["provider"],
        "model": provider_row["model"],
        "raw": raw,
    }


def catalog_for_ui() -> list[dict[str, Any]]:
    return catalog()
