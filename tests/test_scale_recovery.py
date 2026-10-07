import json
import hashlib
import pytest
from PIL import Image
from training.prepare_scale_recovery import prepare, scaled_rows


def test_box_transform_preserves_classes_and_geometry():
    assert scaled_rows([[3, .5, .5, .4, .2], [8, .2, .3, .1, .1]], .5, .25, .1) == [
        [3, .5, .35, .2, .1], [8, .35, .25, .05, .05]]


def test_quarantine_and_augmentation_train_only(tmp_path):
    source = tmp_path/'source'
    for split in ('train', 'val', 'test'):
        (source/split/'images').mkdir(parents=True)
        (source/split/'labels').mkdir()
        for name in ('good', 'bad'):
            Image.new('RGB', (40, 40)).save(source/split/'images'/(name+'.png'))
            (source/split/'labels'/(name+'.txt')).write_text('3 0.5 0.5 0.4 0.2\n')
    records = []
    for split in ('train', 'val', 'test'):
        for image in (source/split/'images').iterdir():
            label = source/split/'labels'/(image.stem+'.txt')
            records.append({'source': str(image), 'split': split,
                'sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
                'label_sha256': hashlib.sha256(label.read_bytes()).hexdigest()})
    (source/'manifest.json').write_text(json.dumps({'retained': records}))
    (source/'data.yaml').write_text('train: train/images\nval: val/images\ntest: test/images\nnames: [Blood, Fingerprint, Glass, Hammer]\n')
    findings = tmp_path/'findings.json'
    findings.write_text(json.dumps({'findings': [{'image': 'bad.png', 'status': 'VISUALLY_VERIFIED_LABEL_ERROR'}]}))
    output = tmp_path/'output'
    result = prepare(source, output, findings)
    assert len(result['excluded']) == 1
    assert len(result['augmented']) == 3
    assert len(result['retained']) == 5
    assert (source/'train/images/bad.png').exists()
    assert not (output/'train/images/bad.png').exists()
    assert (output/'test/images/bad.png').exists()
    assert not (output/'test/images/scale375_good.png').exists()
    with pytest.raises(ValueError, match='new output'):
        prepare(source, output, findings)
    (source/'train/labels/good.txt').write_text('3 0.2 0.2 0.4 0.2\n')
    with pytest.raises(ValueError, match='audited manifest'):
        prepare(source, tmp_path/'changed', findings)
    assert not (tmp_path/'changed').exists()
