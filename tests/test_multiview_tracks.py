from types import SimpleNamespace as NS
from backend.evidence.graph.entity_linking import shared_track_groups


def groups(rows):
    det = [NS(id=i, image_id=p, object_name='Hammer', entity_id=None) for i,p,t in rows]
    coords = {i:NS(source='reconstructed_3d', central_tracks=set(t)) for i,p,t in rows}
    return shared_track_groups(det, coords)


def test_two_angles_one_group_but_distinct_same_class_stays_separate():
    assert groups([('a','1',[1,2,3]),('b','2',[1,2,3]),('c','1',[4,5,6])]) == [['a','b']]


def test_same_view_conflict_or_chain_is_unresolved():
    assert groups([('a','1',[1,2,3]),('b','2',[1,2,3]),('c','1',[1,2,3])]) == []
    assert groups([('a','1',[1,2,3]),('b','2',[1,2,3,4,5,6]),('c','3',[4,5,6])]) == []
