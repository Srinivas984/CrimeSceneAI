import hashlib
from PIL import Image
import pytest
from demo.benchmark_input_conditions import prepare_images


@pytest.mark.parametrize('perturbation',['original','darkened','image-space-mask'])
def test_photographic_stress_copies_do_not_modify_sources(tmp_path,perturbation):
    source=tmp_path/'source';source.mkdir()
    path=source/'photo-01.png'
    Image.new('RGB',(40,30),(200,160,100)).save(path)
    before=path.read_bytes()
    hashes=prepare_images(source,tmp_path/'derived',[1],perturbation)
    assert path.read_bytes()==before
    assert hashes[path.name]==hashlib.sha256(before).hexdigest()
    with Image.open(tmp_path/'derived'/path.name) as image:
        assert image.size==(40,30)
        assert image.getpixel((20,15))=={'original':(200,160,100),'darkened':(30,24,15),'image-space-mask':(0,0,0)}[perturbation]
    with pytest.raises(ValueError,match='overwrite'):
        prepare_images(source,tmp_path/'derived',[1],perturbation)
