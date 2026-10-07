from backend.evidence.graph.entity_linking import EntityLinkCandidate, propose_entity_groups


def _candidate(
    detection_id: str,
    evidence_class: str = "Hammer",
    coordinate_source: str = "reconstructed_3d",
    coordinate: tuple[float | None, float | None, float | None] = (0.0, 0.0, 0.0),
) -> EntityLinkCandidate:
    return EntityLinkCandidate(
        detection_id=detection_id,
        case_id="case-1",
        evidence_class=evidence_class,
        coordinate_source=coordinate_source,
        x=coordinate[0],
        y=coordinate[1],
        z=coordinate[2],
    )


def test_same_class_close_reconstructed_coordinates_propose_one_entity_group():
    proposals = propose_entity_groups([
        _candidate("hammer-a", coordinate=(1.0, 2.0, 3.0)),
        _candidate("hammer-b", coordinate=(1.08, 2.02, 3.01)),
    ])

    assert len(proposals) == 1
    assert proposals[0].canonical_class == "hammer"
    assert proposals[0].detection_ids == ("hammer-a", "hammer-b")
    assert proposals[0].status == "auto_linked"


def test_same_class_far_reconstructed_coordinates_are_not_linked():
    proposals = propose_entity_groups([
        _candidate("hammer-a", coordinate=(1.0, 2.0, 3.0)),
        _candidate("hammer-b", coordinate=(1.3, 2.0, 3.0)),
    ])

    assert proposals == []


def test_same_class_without_real_3d_coordinates_are_not_linked():
    proposals = propose_entity_groups([
        _candidate("hammer-a", coordinate_source="image_plane_fallback", coordinate=(1.0, 2.0, None)),
        _candidate("hammer-b", coordinate=(1.01, 2.0, 3.0)),
    ])

    assert proposals == []


def test_different_classes_are_never_linked_even_when_coordinates_match():
    proposals = propose_entity_groups([
        _candidate("hammer-a", evidence_class="Hammer", coordinate=(1.0, 2.0, 3.0)),
        _candidate("knife-a", evidence_class="Knife", coordinate=(1.0, 2.0, 3.0)),
    ])

    assert proposals == []
