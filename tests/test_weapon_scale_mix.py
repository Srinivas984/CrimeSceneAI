import pytest
from training.prepare_weapon_scale_mix import scale_boxes


def test_whole_image_scale_transform_preserves_every_class_and_box():
    rows=[[0,.5,.5,.2,.4],[1,.1,.2,.1,.2],[2,.75,.5,.3,.5]]
    before=[r[:] for r in rows]
    result=scale_boxes(rows,320,160,100,200)
    assert len(result)==3
    assert [r[0] for r in result]==[0,1,2]
    assert result[0][1:]==pytest.approx([260/640,280/640,64/640,64/640])
    assert rows==before


def test_full_extent_box_fits_scaled_image_without_losing_border():
    result=scale_boxes([[2,.5,.5,1,1]],224,224,416,416)[0]
    _,x,y,w,h=result
    assert x-w/2==pytest.approx(416/640)
    assert y-h/2==pytest.approx(416/640)
    assert x+w/2==pytest.approx(1)
    assert y+h/2==pytest.approx(1)
