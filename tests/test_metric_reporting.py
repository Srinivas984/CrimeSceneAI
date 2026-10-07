from types import SimpleNamespace

from training.metric_reporting import per_class_metrics


def test_absent_class_does_not_inherit_aggregate_map():
    metrics = SimpleNamespace(names={0: 'Knife', 1: 'Rope'}, nt_per_class=[10, 0],
                              box=SimpleNamespace(ap_class_index=[0], ap=[.6], maps=[.6, .6]))
    report = per_class_metrics(metrics)
    assert report['Knife'] == {'ap50_95': .6, 'test_instances': 10}
    assert report['Rope'] == {'ap50_95': None, 'test_instances': 0}
