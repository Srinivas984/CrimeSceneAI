import hashlib

import pytest
from PIL import Image

from training.review_training_labels import review


def test_review_only_training_and_preserves_sources(tmp_path):
    source = tmp_path / 'dataset'
    for split in ('train', 'test'):
        (source / split / 'images').mkdir(parents=True)
        (source / split / 'labels').mkdir()
        Image.new('RGB', (80, 60)).save(source / split / 'images' / 'one.png')
        (source / split / 'labels' / 'one.txt').write_text('0 0.5 0.5 0.2 0.4\n')
    (source / 'data.yaml').write_text('train: train/images\ntest: test/images\nnames: [Hammer]\n')
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
    output = tmp_path / 'review'
    result = review(source, output, classes=('Hammer',))
    assert result['classes']['Hammer']['instances'] == 1
    assert result['split'] == 'train'
    assert (output / 'Hammer.jpg').exists()
    assert before == {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
    with pytest.raises(ValueError, match='new output'):
        review(source, output)
