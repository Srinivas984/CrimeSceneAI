import json
from types import SimpleNamespace
from training.training_progress import TrainingProgress, completed_epochs, write_status


def test_progress_before_first_epoch_and_batch_heartbeat(tmp_path):
    status = {}
    saves = []
    progress = TrainingProgress(status,lambda:saves.append(dict(status)),tmp_path/'results.csv',interval=0)
    trainer=SimpleNamespace(epoch=0,train_loader=[1,2,3,4])
    progress.epoch_start(trainer)
    progress.batch_end(trainer)
    assert saves[-1]['epoch_completed']==0
    assert saves[-1]['epoch_current']==1
    assert saves[-1]['epoch_percent']==25
    assert saves[-1]['batches_completed']==1


def test_final_validation_does_not_invent_extra_epoch(tmp_path):
    result=tmp_path/'results.csv'
    result.write_text('epoch,metric\n11,0.4\n12,0.5\n')
    status={}
    progress=TrainingProgress(status,lambda:None,result)
    trainer=SimpleNamespace(epoch=12,metrics={'mAP':.5})
    progress.fit_epoch_end(trainer)
    progress.fit_epoch_end(trainer)
    assert status['epoch_completed']==12
    assert completed_epochs(result)==12


def test_resumed_epoch_preserves_completed_count(tmp_path):
    result=tmp_path/'results.csv'
    result.write_text('epoch,metric\n17,0.5\n')
    status={}
    progress=TrainingProgress(status,lambda:None,result)
    progress.epoch_start(SimpleNamespace(epoch=17,train_loader=[1,2]))
    assert status['epoch_completed']==17
    assert status['epoch_current']==18


def test_status_write_is_complete_json_and_replaces_previous(tmp_path):
    path=tmp_path/'status.json'
    write_status(path,{'state':'TRAINING','epoch_completed':0})
    write_status(path,{'state':'COMPLETE','epoch_completed':12})
    assert json.loads(path.read_text())=={'state':'COMPLETE','epoch_completed':12}
    assert not list(tmp_path.glob('*.tmp'))
