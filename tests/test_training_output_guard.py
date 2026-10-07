import sys

import pytest

from training.train import main


def test_training_refuses_to_overwrite_existing_run(tmp_path, monkeypatch):
    existing = tmp_path / 'candidate'
    existing.mkdir()
    checkpoint = existing / 'best.pt'
    checkpoint.write_bytes(b'preserve-existing-checkpoint')
    monkeypatch.setattr(sys, 'argv', ['train', '--clean', '--output-dir', str(existing)])
    with pytest.raises(SystemExit, match='not empty'):
        main()
    assert checkpoint.read_bytes() == b'preserve-existing-checkpoint'
