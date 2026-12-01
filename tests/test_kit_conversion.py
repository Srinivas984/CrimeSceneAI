import pytest
from training.prepare_kit_weapons import parse_labels
from training.combine_kit_training import select_frames


NAMES = ['unused1','bowl','knife','screwdriver','cuttingboard','whisk','hammer']


def test_archive_ids_differ_from_derived_data_ids():
    assert parse_labels('2 .5 .5 .2 .1\n6 .4 .4 .1 .2\n1 .3 .3 .1 .1',NAMES) == [
        [1,.5,.5,.2,.1],[2,.4,.4,.1,.2]]


@pytest.mark.parametrize('row',['6 .9 .5 .5 .1','6 .5 .5 0 .1','6 nan .5 .1 .1','7 .5 .5 .1 .1'])
def test_invalid_boxes_and_ids_rejected(row):
    with pytest.raises(ValueError):
        parse_labels(row,NAMES)


def test_recording_cap_and_heldout_exclusion():
    records=[{'split':split,'boxes':[[2,.5,.5,.1,.1]],'date':'01-01-2020',
              'output':f'{split}/recording_01-01-2020_12-00-00_rgb_frame_{i}.jpg'}
             for split in ('train','val','test') for i in range(20)]
    selected=select_frames(records)
    assert len(selected)==5
    assert all(r['split']=='train' for r in selected)
    assert len(select_frames(records,1))==1
