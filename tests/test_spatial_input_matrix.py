"""Geometry-input regression matrix, not a YOLO/COLMAP image-quality benchmark.

Support loss simulates the downstream absence of correspondences under low
light/occlusion. It does not claim either upstream algorithm was evaluated on
those photographic conditions. All artifacts are isolated synthetic fixtures.
"""
import json
import struct
from types import SimpleNamespace

import pytest

from backend.evidence.graph.registration import MINIMUM_OBSERVATIONS, associate_detections_in_sparse_model
from backend.reconstruction.spatial_analysis import propose_entities


@pytest.mark.parametrize('photo_count', [1, 2, 5])
@pytest.mark.parametrize('support', [0, 1, 2, 5])
def test_photo_count_and_correspondence_loss_matrix(tmp_path, photo_count, support):
    images, detections = [], []
    with (tmp_path/'images.bin').open('wb') as stream:
        stream.write(struct.pack('<Q', photo_count))
        for index in range(photo_count):
            name = f'view-{index}.png'
            images.append(SimpleNamespace(id=str(index),file_name=name,file_path=str(tmp_path/name)))
            detections.append(SimpleNamespace(id=f'd-{index}',image_id=str(index),bbox=json.dumps([10,10,70,70])))
            stream.write(struct.pack('<i7di', index+1, 1,0,0,0, index*.1,0,0, 1))
            stream.write(name.encode()+b'\0')
            stream.write(struct.pack('<Q', support))
            for point in range(support):
                stream.write(struct.pack('<ddq', 20+point+index,30+point,point+1))
    with (tmp_path/'points3D.bin').open('wb') as stream:
        stream.write(struct.pack('<Q', 5))
        for point in range(5):
            stream.write(struct.pack('<QdddBBBdQ', point+1,1+point*.01,2,3,255,255,255,.1,photo_count))
            for index in range(photo_count):
                stream.write(struct.pack('<ii',index+1,point))
    first=associate_detections_in_sparse_model(detections,images,tmp_path)
    assert first==associate_detections_in_sparse_model(detections,images,tmp_path)
    assert len(first)==photo_count
    assert MINIMUM_OBSERVATIONS==2
    for coordinate in first.values():
        assert 0 <= coordinate.confidence <= 1
        assert coordinate.observation_count==support
        assert coordinate.source==('reconstructed_3d' if support>=2 else 'image_plane_fallback')
        if support<2: assert coordinate.z is None


def test_multiple_same_class_objects_remain_separate_across_views():
    observations=[]
    for object_index in range(2):
        for image in range(5):
            observations.append({'id':f'{object_index}-{image}','image_id':str(image),'class':'Hammer',
                                 'position':[object_index+image*.005,0,0], 'coordinate_source':'reconstructed_3d',
                                 'coordinate_confidence':.8,'uncertainty_metres':.02})
    groups=propose_entities(observations)
    assert len(groups)==2
    assert all(len(group['observation_ids'])==5 and group['status']=='ESTIMATED' for group in groups)
    assert groups==propose_entities(list(reversed(observations)))
