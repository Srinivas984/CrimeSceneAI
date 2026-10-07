import json

import pytest
import yaml

from training.prepare_recovery_dataset import prepare


def test_copy_deduplicates_and_quarantines_without_mutating_source(tmp_path):
    source = tmp_path/'source'
    for split in ('train', 'val', 'test'):
        (source/split/'images').mkdir(parents=True)
        (source/split/'labels').mkdir()
    (source/'data.yaml').write_text(yaml.safe_dump(dict(names=['Knife'], nc=1,
        train='train/images', val='val/images', test='test/images')))
    for name, content, label in [('a', b'one', '0 .5 .5 .2 .2'), ('b', b'one', '0 .5 .5 .2 .2'),
                                  ('c', b'two', '0 .5 .5 .2 .2'), ('d', b'two', '0 .5 .5 .4 .4')]:
        (source/'train/images'/f'{name}.png').write_bytes(content)
        (source/'train/labels'/f'{name}.txt').write_text(label)
    destination = tmp_path/'candidate'
    report = prepare(source, destination)
    assert len(report['retained']) == 1
    assert len(report['excluded']) == 3
    assert len(list((source/'train/images').iterdir())) == 4
    assert json.loads((destination/'manifest.json').read_text())['status'] == 'COMPLETE'
    with pytest.raises(ValueError, match='new destination'):
        prepare(source, destination)
