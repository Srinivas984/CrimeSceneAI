"""Conservative, pure proposals for cross-image physical-evidence linking."""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import groupby
from typing import Iterable

from backend.config.settings import ENTITY_LINK_DISTANCE_METERS


RECONSTRUCTED_3D_SOURCE = "reconstructed_3d"


@dataclass(frozen=True)
class EntityLinkCandidate:
    """One persisted detection paired with its coordinate provenance."""

    detection_id: str
    case_id: str
    evidence_class: str
    coordinate_source: str
    x: float | None
    y: float | None
    z: float | None


@dataclass(frozen=True)
class ProposedEntityGroup:
    """A proposed canonical entity; a caller must decide whether to persist it."""

    case_id: str
    canonical_class: str
    detection_ids: tuple[str, ...]
    status: str = "auto_linked"


def propose_entity_groups(
    candidates: Iterable[EntityLinkCandidate],
    distance_threshold_meters: float = ENTITY_LINK_DISTANCE_METERS,
) -> list[ProposedEntityGroup]:
    """Return only high-confidence cross-image group proposals without changing storage.

    Candidates must have a real reconstructed 3D coordinate. Groups use complete-link
    clustering: every pair in a group must be within the threshold, avoiding a chain of
    individually close observations that would merge objects farther apart overall.
    """

    if distance_threshold_meters <= 0:
        raise ValueError("distance_threshold_meters must be greater than zero")

    eligible = sorted(
        (candidate for candidate in candidates if _has_reconstructed_3d_coordinate(candidate)),
        key=lambda candidate: (candidate.case_id, _normalise_class(candidate.evidence_class), candidate.detection_id),
    )
    proposals: list[ProposedEntityGroup] = []
    key = lambda candidate: (candidate.case_id, _normalise_class(candidate.evidence_class))
    for (case_id, canonical_class), class_candidates in groupby(eligible, key=key):
        groups: list[list[EntityLinkCandidate]] = []
        for candidate in class_candidates:
            compatible_group = next(
                (
                    group
                    for group in groups
                    if all(_distance(candidate, member) <= distance_threshold_meters for member in group)
                ),
                None,
            )
            if compatible_group is None:
                groups.append([candidate])
            else:
                compatible_group.append(candidate)

        for group in groups:
            if len(group) >= 2:
                proposals.append(
                    ProposedEntityGroup(
                        case_id=case_id,
                        canonical_class=canonical_class,
                        detection_ids=tuple(candidate.detection_id for candidate in group),
                    )
                )
    return proposals


def _has_reconstructed_3d_coordinate(candidate: EntityLinkCandidate) -> bool:
    return (
        candidate.coordinate_source == RECONSTRUCTED_3D_SOURCE
        and all(value is not None and math.isfinite(float(value)) for value in (candidate.x, candidate.y, candidate.z))
    )


def _distance(first: EntityLinkCandidate, second: EntityLinkCandidate) -> float:
    return math.dist((float(first.x), float(first.y), float(first.z)), (float(second.x), float(second.y), float(second.z)))


def _normalise_class(value: str) -> str:
    return str(value).strip().casefold()


def shared_track_groups(detections, coordinates):
    """Conservative scene-local same-instance hypotheses, not verified identities."""
    from itertools import combinations
    pool = [d for d in detections if not d.entity_id and d.image_id
            and _normalise_class(d.object_name) in {"knife", "hammer", "gun", "handgun"}
            and coordinates[d.id].source == RECONSTRUCTED_3D_SOURCE]
    neighbors = {d.id: set() for d in pool}
    photos = {d.id: d.image_id for d in pool}
    for a, b in combinations(pool, 2):
        if a.image_id == b.image_id or a.object_name.casefold() != b.object_name.casefold():
            continue
        x, y = coordinates[a.id].central_tracks, coordinates[b.id].central_tracks
        overlap = len(x & y)
        if overlap >= 3 and overlap * 2 >= max(len(x), len(y)):
            neighbors[a.id].add(b.id)
            neighbors[b.id].add(a.id)
    groups = []
    seen = set()
    for root in sorted(neighbors):
        if root in seen:
            continue
        pending, component = [root], set()
        while pending:
            item = pending.pop()
            if item not in component:
                component.add(item)
                pending.extend(neighbors[item] - component)
        seen.update(component)
        if (len(component) > 1 and len({photos[i] for i in component}) == len(component)
                and all(neighbors[i] == component - {i} for i in component)):
            groups.append(sorted(component))
    return groups
