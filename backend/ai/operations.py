"""The allow-list of editing operations the AI may request.

The assistant never runs code. It can only name one of these operations with
parameters that are validated here against the real project, and the user
approves the whole plan before anything changes.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from ..video.editmodel import EditState, Segment, new_segment_id
from ..video.engine import Asset


class OperationError(ValueError):
    """An operation is not allowed or does not fit the project."""


class BaseOperation(BaseModel):
    type: str

    def describe(self, assets: dict[str, Asset], state: EditState) -> str:
        return self.type


class AddClip(BaseOperation):
    type: Literal["add_clip"] = "add_clip"
    asset_id: str
    start: float = Field(default=0.0, ge=0.0)
    end: float | None = Field(default=None, ge=0.0)
    position: int | None = Field(default=None, ge=0)

    def describe(self, assets, state) -> str:
        asset = assets.get(self.asset_id)
        name = asset.path.name if asset else self.asset_id
        end = self.end if self.end is not None else (asset.duration if asset else 0)
        return f"add {name} from {self.start:.1f}s to {end:.1f}s"


class TrimClip(BaseOperation):
    type: Literal["trim_clip"] = "trim_clip"
    segment_id: str
    start: float | None = Field(default=None, ge=0.0)
    end: float | None = Field(default=None, ge=0.0)

    def describe(self, assets, state) -> str:
        return f"trim clip {self.segment_id}" + (
            f" to {self.start:.1f}s-{self.end:.1f}s" if self.start is not None and self.end is not None else ""
        )


class SetSpeed(BaseOperation):
    type: Literal["set_speed"] = "set_speed"
    segment_id: str | None = None
    speed: float = Field(ge=0.25, le=4.0)

    def describe(self, assets, state) -> str:
        target = "all clips" if not self.segment_id else f"clip {self.segment_id}"
        return f"set speed {self.speed:.2f}x on {target}"


class SetVolume(BaseOperation):
    type: Literal["set_volume"] = "set_volume"
    segment_id: str | None = None
    volume: float = Field(ge=0.0, le=2.0)

    def describe(self, assets, state) -> str:
        target = "all clips" if not self.segment_id else f"clip {self.segment_id}"
        return f"set volume {self.volume:.2f} on {target}"


class SplitClip(BaseOperation):
    type: Literal["split_clip"] = "split_clip"
    segment_id: str
    at: float = Field(gt=0.0)

    def describe(self, assets, state) -> str:
        return f"split clip {self.segment_id} at {self.at:.1f}s"


class DeleteClip(BaseOperation):
    type: Literal["delete_clip"] = "delete_clip"
    segment_id: str

    def describe(self, assets, state) -> str:
        return f"remove clip {self.segment_id}"


class ReorderClips(BaseOperation):
    type: Literal["reorder_clips"] = "reorder_clips"
    order: list[str]

    def describe(self, assets, state) -> str:
        return f"reorder the {len(self.order)} clips"


class ClearEdit(BaseOperation):
    type: Literal["clear_edit"] = "clear_edit"

    def describe(self, assets, state) -> str:
        return "clear the edit list"


class SetExport(BaseOperation):
    type: Literal["set_export"] = "set_export"
    format: Literal["mp4", "mov", "webm"] | None = None
    resolution: Literal["source", "720p", "1080p", "1440p", "4k"] | None = None
    aspect: Literal["source", "16:9", "9:16", "1:1", "4:5"] | None = None
    fps: Literal[24, 25, 30, 60] | None = None
    quality: Literal["standard", "high", "maximum"] | None = None

    def describe(self, assets, state) -> str:
        parts = [
            f"{key}={value}"
            for key, value in self.model_dump(exclude={"type"}).items()
            if value is not None
        ]
        return "set export " + ", ".join(parts)


class RemoveSilences(BaseOperation):
    type: Literal["remove_silences"] = "remove_silences"
    segment_id: str | None = None
    padding: float = Field(default=0.12, ge=0.0, le=0.5)

    def describe(self, assets, state) -> str:
        target = "every clip" if not self.segment_id else f"clip {self.segment_id}"
        return f"remove silences from {target}"


class RemoveBlackFrames(BaseOperation):
    type: Literal["remove_black_frames"] = "remove_black_frames"
    segment_id: str | None = None

    def describe(self, assets, state) -> str:
        target = "every clip" if not self.segment_id else f"clip {self.segment_id}"
        return f"remove black stretches from {target}"


class RemoveRepeatedShots(BaseOperation):
    type: Literal["remove_repeated_shots"] = "remove_repeated_shots"
    segment_id: str | None = None
    similarity: float = Field(default=0.94, ge=0.5, le=1.0)

    def describe(self, assets, state) -> str:
        return f"drop repeated shots (similarity {self.similarity:.2f})"


class KeepHighlights(BaseOperation):
    type: Literal["keep_highlights"] = "keep_highlights"
    target_duration: float = Field(gt=1.0, le=3600.0)
    segment_id: str | None = None

    def describe(self, assets, state) -> str:
        return f"keep about {self.target_duration:.0f}s of the strongest moments"


class SplitAtScenes(BaseOperation):
    type: Literal["split_at_scenes"] = "split_at_scenes"
    segment_id: str

    def describe(self, assets, state) -> str:
        return f"split clip {self.segment_id} at its scene changes"


ALLOWED: dict[str, type[BaseOperation]] = {
    "add_clip": AddClip,
    "trim_clip": TrimClip,
    "set_speed": SetSpeed,
    "set_volume": SetVolume,
    "split_clip": SplitClip,
    "delete_clip": DeleteClip,
    "reorder_clips": ReorderClips,
    "clear_edit": ClearEdit,
    "set_export": SetExport,
    "remove_silences": RemoveSilences,
    "remove_black_frames": RemoveBlackFrames,
    "remove_repeated_shots": RemoveRepeatedShots,
    "keep_highlights": KeepHighlights,
    "split_at_scenes": SplitAtScenes,
}

ANALYSIS_OPERATIONS = (RemoveSilences, RemoveBlackFrames, RemoveRepeatedShots, KeepHighlights, SplitAtScenes)

MAX_OPERATIONS = 200


def catalog() -> list[dict[str, Any]]:
    """The operation list handed to the model and shown in the UI."""
    return [
        {
            "type": name,
            "fields": {
                key: (value.annotation.__name__ if hasattr(value.annotation, "__name__") else str(value.annotation))
                for key, value in model.model_fields.items()
                if key != "type"
            },
        }
        for name, model in ALLOWED.items()
    ]


def parse_operations(raw: list[dict[str, Any]]) -> list[BaseOperation]:
    if not isinstance(raw, list):
        raise OperationError("The plan's operations must be a list.")
    if len(raw) > MAX_OPERATIONS:
        raise OperationError(f"A plan may contain at most {MAX_OPERATIONS} operations.")
    operations: list[BaseOperation] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict) or "type" not in item:
            raise OperationError(f"Operation {index} has no type.")
        kind = item["type"]
        model = ALLOWED.get(kind)
        if model is None:
            raise OperationError(
                f"Operation {index} asks for '{kind}', which Wesam does not allow. "
                f"Allowed operations: {', '.join(sorted(ALLOWED))}."
            )
        try:
            operations.append(model.model_validate(item))
        except Exception as exc:
            raise OperationError(f"Operation {index} ({kind}) is invalid: {exc}") from exc
    return operations


def _asset_analysis(analysis: dict[str, dict] | None, asset_id: str) -> dict:
    if analysis is None:
        raise OperationError("This cut needs the media measured first, and no analysis was supplied.")
    data = analysis.get(asset_id)
    if not data:
        raise OperationError("That video has not been measured yet, so there is nothing to cut on.")
    if data.get("error"):
        raise OperationError(f"The analysis for that video failed: {data['error'][:160]}")
    return data


def _overlap(ranges: list[dict], start: float, end: float, pad: float = 0.0) -> list[tuple[float, float]]:
    found = []
    for item in ranges or []:
        s0 = max(start, float(item["start"]) - pad)
        s1 = min(end, float(item["end"]) + pad)
        if s1 - s0 > 0.02:
            found.append((s0, s1))
    return found


def _subtract(start: float, end: float, cuts: list[tuple[float, float]], min_piece: float = 0.2) -> list[tuple[float, float]]:
    pieces = [(start, end)]
    for cut_start, cut_end in sorted(cuts):
        next_pieces = []
        for piece_start, piece_end in pieces:
            if cut_end <= piece_start or cut_start >= piece_end:
                next_pieces.append((piece_start, piece_end))
                continue
            if cut_start > piece_start:
                next_pieces.append((piece_start, cut_start))
            if cut_end < piece_end:
                next_pieces.append((cut_end, piece_end))
        pieces = next_pieces
    return [(a, b) for a, b in pieces if b - a >= min_piece]


def _replace_segment(state: EditState, segment: Segment, pieces: list[tuple[float, float]], reason: str) -> None:
    position = state.segments.index(segment)
    if not pieces:
        state.segments.pop(position)
        return
    replacements = [
        segment.model_copy(update={"id": new_segment_id(), "start": round(a, 3), "end": round(b, 3)})
        for a, b in pieces
    ]
    state.segments[position : position + 1] = replacements


def _segment_energy(data: dict, start: float, end: float) -> float:
    energy = data.get("energy") or []
    if not energy:
        return 0.0
    step = 0.5
    first = max(0, int(start / step))
    last = min(len(energy), int(end / step) + 1)
    window = energy[first:last]
    return sum(window) / len(window) if window else 0.0


def _hash_distance(first: str, second: str) -> int:
    if not first or not second:
        return 64
    return bin(int(first, 16) ^ int(second, 16)).count("1")


def _segment(state: EditState, segment_id: str) -> Segment:
    for segment in state.segments:
        if segment.id == segment_id:
            return segment
    raise OperationError(f"There is no clip with id {segment_id} in the edit list.")


def needs_analysis(operations: list[BaseOperation]) -> bool:
    return any(isinstance(operation, ANALYSIS_OPERATIONS) for operation in operations)


def apply_operations(
    state: EditState,
    operations: list[BaseOperation],
    assets: dict[str, Asset],
    analysis: dict[str, dict] | None = None,
) -> tuple[EditState, list[str]]:
    """Apply operations to a copy of the state. Nothing is saved here."""
    new_state = state.model_copy(deep=True)
    log: list[str] = []

    for index, operation in enumerate(operations, start=1):
        try:
            if isinstance(operation, ClearEdit):
                new_state.segments = []

            elif isinstance(operation, AddClip):
                asset = assets.get(operation.asset_id)
                if asset is None:
                    raise OperationError(f"There is no video with id {operation.asset_id} in this project.")
                end = operation.end if operation.end is not None else asset.duration
                if end - operation.start < 0.05:
                    raise OperationError("That clip would be empty.")
                segment = Segment(
                    id=new_segment_id(),
                    asset_id=asset.id,
                    start=operation.start,
                    end=min(end, asset.duration),
                )
                position = operation.position if operation.position is not None else len(new_state.segments)
                position = max(0, min(position, len(new_state.segments)))
                new_state.segments.insert(position, segment)

            elif isinstance(operation, TrimClip):
                segment = _segment(new_state, operation.segment_id)
                asset = assets.get(segment.asset_id)
                if asset is None:
                    raise OperationError("That clip's video is missing from the project.")
                if operation.start is not None:
                    segment.start = operation.start
                if operation.end is not None:
                    if operation.end > asset.duration + 0.05:
                        raise OperationError(
                            f"That video is only {asset.duration:.2f}s long, so it cannot end at "
                            f"{operation.end:.2f}s."
                        )
                    segment.end = operation.end
                end = segment.resolved_end(asset.duration)
                if end - segment.start < 0.05:
                    raise OperationError("That trim would leave an empty clip.")
                if segment.start >= asset.duration:
                    raise OperationError("The trim starts after the end of the video.")

            elif isinstance(operation, SetSpeed):
                targets = (
                    [_segment(new_state, operation.segment_id)]
                    if operation.segment_id
                    else new_state.segments
                )
                if not targets:
                    raise OperationError("There are no clips to change.")
                for segment in targets:
                    segment.speed = operation.speed

            elif isinstance(operation, SetVolume):
                targets = (
                    [_segment(new_state, operation.segment_id)]
                    if operation.segment_id
                    else new_state.segments
                )
                if not targets:
                    raise OperationError("There are no clips to change.")
                for segment in targets:
                    segment.volume = operation.volume

            elif isinstance(operation, SplitClip):
                segment = _segment(new_state, operation.segment_id)
                asset = assets.get(segment.asset_id)
                end = segment.resolved_end(asset.duration) if asset else (segment.end or 0)
                if not (segment.start + 0.05 < operation.at < end - 0.05):
                    raise OperationError(
                        f"The split point {operation.at:.2f}s is not inside that clip "
                        f"({segment.start:.2f}s-{end:.2f}s)."
                    )
                position = new_state.segments.index(segment)
                first = segment.model_copy(update={"id": new_segment_id(), "end": operation.at})
                second = segment.model_copy(update={"id": new_segment_id(), "start": operation.at})
                new_state.segments[position : position + 1] = [first, second]

            elif isinstance(operation, DeleteClip):
                segment = _segment(new_state, operation.segment_id)
                new_state.segments.remove(segment)

            elif isinstance(operation, ReorderClips):
                if sorted(operation.order) != sorted(s.id for s in new_state.segments):
                    raise OperationError("The new order must list every clip exactly once.")
                by_id = {s.id: s for s in new_state.segments}
                new_state.segments = [by_id[segment_id] for segment_id in operation.order]

            elif isinstance(operation, RemoveSilences):
                targets = [_segment(new_state, operation.segment_id)] if operation.segment_id else list(new_state.segments)
                if not targets:
                    raise OperationError("There are no clips to clean up.")
                for segment in targets:
                    asset = assets.get(segment.asset_id)
                    if asset is None:
                        raise OperationError("That clip's video is missing from the project.")
                    data = _asset_analysis(analysis, segment.asset_id)
                    end = segment.resolved_end(asset.duration)
                    cuts = _overlap(data.get("silences", []), segment.start, end, operation.padding)
                    if not cuts:
                        continue
                    _replace_segment(new_state, segment, _subtract(segment.start, end, cuts), "silence")
                log_lines = None

            elif isinstance(operation, RemoveBlackFrames):
                targets = [_segment(new_state, operation.segment_id)] if operation.segment_id else list(new_state.segments)
                for segment in targets:
                    asset = assets.get(segment.asset_id)
                    if asset is None:
                        raise OperationError("That clip's video is missing from the project.")
                    data = _asset_analysis(analysis, segment.asset_id)
                    end = segment.resolved_end(asset.duration)
                    cuts = _overlap(data.get("black", []), segment.start, end)
                    if cuts:
                        _replace_segment(new_state, segment, _subtract(segment.start, end, cuts), "black")

            elif isinstance(operation, RemoveRepeatedShots):
                targets = [_segment(new_state, operation.segment_id)] if operation.segment_id else list(new_state.segments)
                for segment in targets:
                    asset = assets.get(segment.asset_id)
                    if asset is None:
                        raise OperationError("That clip's video is missing from the project.")
                    data = _asset_analysis(analysis, segment.asset_id)
                    end = segment.resolved_end(asset.duration)
                    kept_hashes: list[str] = []
                    cuts: list[tuple[float, float]] = []
                    for scene, hashed in zip(data.get("scenes", []), data.get("scene_hashes", [])):
                        scene_start, scene_end = float(scene["start"]), float(scene["end"])
                        if scene_end <= segment.start or scene_start >= end:
                            continue
                        fingerprint = hashed.get("hash", "")
                        threshold = int(round(64 * operation.similarity))
                        if fingerprint and any(_hash_distance(fingerprint, other) <= 64 - threshold for other in kept_hashes):
                            cuts.append((max(scene_start, segment.start), min(scene_end, end)))
                        else:
                            kept_hashes.append(fingerprint)
                    if cuts:
                        _replace_segment(new_state, segment, _subtract(segment.start, end, cuts), "repeated")

            elif isinstance(operation, KeepHighlights):
                targets = [_segment(new_state, operation.segment_id)] if operation.segment_id else list(new_state.segments)
                if not targets:
                    raise OperationError("There are no clips to choose highlights from.")
                budget_left = operation.target_duration
                rebuilt: list[Segment] = []
                for segment in targets:
                    if budget_left <= 0.5:
                        break
                    asset = assets.get(segment.asset_id)
                    if asset is None:
                        raise OperationError("That clip's video is missing from the project.")
                    data = _asset_analysis(analysis, segment.asset_id)
                    end = segment.resolved_end(asset.duration)
                    scored: list[tuple[float, float, float]] = []
                    for scene in data.get("scenes", []):
                        scene_start = max(float(scene["start"]), segment.start)
                        scene_end = min(float(scene["end"]), end)
                        if scene_end - scene_start < 0.6:
                            continue
                        loudness = _segment_energy(data, scene_start, scene_end)
                        fit = 1.0 - min(1.0, abs((scene_end - scene_start) - 7.0) / 7.0)
                        scored.append((0.65 * loudness + 0.35 * fit, scene_start, scene_end))
                    if not scored:
                        continue
                    scored.sort(key=lambda item: item[0], reverse=True)
                    chosen: list[tuple[float, float]] = []
                    used = 0.0
                    for _, scene_start, scene_end in scored:
                        if used >= budget_left:
                            break
                        length = scene_end - scene_start
                        if used + length > budget_left * 1.25:
                            continue
                        chosen.append((scene_start, scene_end))
                        used += length
                    chosen.sort()
                    budget_left = max(0.0, budget_left - used)
                    rebuilt.extend(
                        segment.model_copy(update={"id": new_segment_id(), "start": round(a, 3), "end": round(b, 3)})
                        for a, b in chosen
                    )
                if not rebuilt:
                    # Nothing fits the budget: keep the single strongest scene instead.
                    best: tuple[float, float, float, str] | None = None
                    for segment in targets:
                        data = _asset_analysis(analysis, segment.asset_id)
                        end = segment.resolved_end(assets[segment.asset_id].duration)
                        for scene in data.get("scenes", []):
                            scene_start = max(float(scene["start"]), segment.start)
                            scene_end = min(float(scene["end"]), end)
                            if scene_end - scene_start < 0.6:
                                continue
                            score = _segment_energy(data, scene_start, scene_end)
                            if best is None or score > best[0]:
                                best = (score, scene_start, scene_end, segment.asset_id)
                    if best is None:
                        raise OperationError("No scenes were long enough to keep.")
                    _, scene_start, scene_end, asset_id = best
                    new_state.segments = [
                        Segment(id=new_segment_id(), asset_id=asset_id, start=round(scene_start, 3), end=round(scene_end, 3))
                    ]
                if rebuilt:
                    new_state.segments = rebuilt

            elif isinstance(operation, SplitAtScenes):
                segment = _segment(new_state, operation.segment_id)
                asset = assets.get(segment.asset_id)
                if asset is None:
                    raise OperationError("That clip's video is missing from the project.")
                data = _asset_analysis(analysis, segment.asset_id)
                end = segment.resolved_end(asset.duration)
                boundaries = sorted(
                    {round(float(scene["start"]), 3) for scene in data.get("scenes", [])}
                    | {round(float(scene["end"]), 3) for scene in data.get("scenes", [])}
                )
                inner = [point for point in boundaries if segment.start + 0.2 < point < end - 0.2]
                if not inner:
                    raise OperationError("There are no scene changes inside that clip.")
                points = [segment.start] + inner + [end]
                pieces = [(points[i], points[i + 1]) for i in range(len(points) - 1) if points[i + 1] - points[i] >= 0.2]
                _replace_segment(new_state, segment, pieces, "scene")

            elif isinstance(operation, SetExport):
                data = operation.model_dump(exclude={"type"}, exclude_none=True)
                new_state.export = new_state.export.model_copy(update=data)

            else:  # pragma: no cover - the registry above makes this unreachable
                raise OperationError(f"Operation {index} is not implemented.")
        except OperationError as exc:
            raise OperationError(f"Operation {index} ({operation.type}): {exc}") from exc

        log.append(operation.describe(assets, new_state))

    return new_state, log


def preview(state: EditState, assets: dict[str, Asset]) -> dict[str, Any]:
    durations = {asset_id: asset.duration for asset_id, asset in assets.items()}
    return {
        "segments": len(state.segments),
        "duration": state.total_duration(durations),
        "export": state.export.model_dump(),
    }
