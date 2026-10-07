from training.audit_labels import validate_label


def test_valid_normalized_label():
    assert validate_label('0 0.5 0.5 0.2 0.4', 4) is None


def test_reject_invalid_labels():
    for text in ('4 0.5 0.5 0.2 0.4', '0 nan 0.5 0.2 0.4', '0 0.5 0.5 0 0.4',
                 '0 0.99 0.5 0.2 0.4', '0 0.5 0.5 0.2', 'bad 0 0 1 1'):
        assert validate_label(text, 4) is not None
