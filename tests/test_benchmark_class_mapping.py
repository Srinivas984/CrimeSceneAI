import pytest
from training.benchmark_compare import validate_class_mapping


def test_class_mapping_accepts_equivalent_yaml_list_and_model_dict():
    validate_class_mapping({0: 'Knife', 1: 'Hammer'}, ['Knife', 'Hammer'])


def test_class_mapping_rejects_wrong_numeric_ids_and_coco_classes():
    with pytest.raises(ValueError, match='class IDs'):
        validate_class_mapping({0: 'Hammer', 1: 'Knife'}, ['Knife', 'Hammer'])
    with pytest.raises(ValueError, match='COCO'):
        validate_class_mapping({0: 'person', 1: 'bicycle'}, ['Blood', 'Finger-print'])
