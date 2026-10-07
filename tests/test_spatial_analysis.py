import numpy as np
import pytest
from backend.reconstruction.spatial_analysis import similarity, transform_points, transform_camera, ray_cloud_estimate, propose_entities, surface_metrics


def camera():
    return {'position':[0,0,0], 'forward':[0,0,1], 'up':[0,-1,0], 'intrinsics':{'model_id':1,'parameters':[100,100,50,50]}}


def test_alignment_and_camera_axes_share_one_frame():
    source=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]])
    target=source*2+[3,4,5]
    fit=similarity(source,target)
    assert np.allclose(transform_points(source,fit),target)
    assert np.allclose(transform_camera(camera(),fit)['position'],[3,4,5])
    assert np.linalg.det(fit['rotation']) == pytest.approx(1)


@pytest.mark.parametrize('count',[1,2])
def test_insufficient_cameras_cannot_define_alignment(count):
    with pytest.raises(ValueError): similarity(np.zeros((count,3)),np.zeros((count,3)))


def test_dense_ray_is_estimated_never_confirmed_and_rejects_behind_camera():
    points=np.array([[x,y,2] for x in (-.01,0,.01) for y in (-.01,0,.01)]+[[0,0,8]])
    result=ray_cloud_estimate(points,camera(),[40,40,60,60])
    assert result['status']=='ESTIMATED'
    assert result['position']==pytest.approx([0,0,2])
    assert 0 < result['coordinate_confidence'] <= .65
    assert result['uncertainty_metres'] > 0
    assert ray_cloud_estimate(-points,camera(),[40,40,60,60])['status']=='UNKNOWN'


def test_no_ray_support_does_not_invent_position():
    assert ray_cloud_estimate(np.array([[10,10,2]]),camera(),[40,40,60,60])['position'] is None


def test_dedup_respects_image_identity_class_and_complete_link_distance():
    def item(i,x,cls='Knife',image=None):
        return {'id':str(i),'class':cls,'image_id':image or str(i),'position':[x,0,0], 'coordinate_source':'reconstructed_3d', 'coordinate_confidence':.8,'uncertainty_metres':.02}
    groups=propose_entities([item(1,0),item(2,.1),item(3,.2),item(4,0,'Hammer'),item(5,.01,image='1')])
    assert groups[0]['observation_ids']==['1','2']
    assert all(len(g['observation_ids'])==1 for g in groups[1:])


@pytest.mark.parametrize('override', [{'uncertainty_metres':None}, {'coordinate_source':'image_plane_fallback'}, {'coordinate_confidence':None}])
def test_unknown_support_does_not_establish_identity(override):
    base={'class':'Knife','position':[0,0,0],'coordinate_source':'reconstructed_3d','coordinate_confidence':.8,'uncertainty_metres':.01}
    records=[dict(base,id='a',image_id='1'),dict(base,id='b',image_id='2',**override)]
    assert all(len(group['observation_ids'])==1 for group in propose_entities(records))


def test_surface_precision_does_not_masquerade_as_completeness():
    result=surface_metrics([[0,0,0]],[[0,0,0],[1,0,0]])['0.05']
    assert result=={'precision':1,'completeness':.5}
