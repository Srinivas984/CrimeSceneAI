import pytest
from training.tiled_inference import tiles, merge, predict
from types import SimpleNamespace
from PIL import Image


def test_tiles_cover_edges_and_small_images():
    result = tiles(1440, 1080)
    assert result[0] == (0, 0, 640, 640)
    assert result[-1] == (800, 440, 1440, 1080)
    assert tiles(100, 80) == [(0, 0, 100, 80)]
    with pytest.raises(ValueError):
        tiles(100, 80, overlap=1)


def test_merge_suppresses_same_class_only():
    a = {'class': 'Knife', 'confidence': .9, 'bbox': [10, 10, 30, 30]}
    b = {**a, 'confidence': .5}
    c = {**b, 'class': 'Hammer'}
    assert merge([b, c, a]) == [a, c]


def test_tile_boxes_are_returned_in_original_image_coordinates():
    class Model:
        names = {0: 'Knife'}
        def predict(self, image, **kwargs):
            box = SimpleNamespace(cls=SimpleNamespace(item=lambda: 0),
                conf=SimpleNamespace(item=lambda: .8),
                xyxy=[SimpleNamespace(tolist=lambda: [1, 2, 11, 12])])
            return [SimpleNamespace(boxes=[box])]
    result = predict(Model(), Image.new('RGB', (1000, 640)))
    assert [p['bbox'] for p in result] == [[1, 2, 11, 12], [361, 2, 371, 12]]
