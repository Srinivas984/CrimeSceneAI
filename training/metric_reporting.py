"""Do not report Ultralytics' aggregate fallback as an absent class's AP."""


def per_class_metrics(metrics):
    names = metrics.names
    measured = {int(index): float(ap) for index, ap in zip(metrics.box.ap_class_index, metrics.box.ap)}
    support = metrics.nt_per_class
    return {
        str(name): {
            'ap50_95': round(measured[index], 6) if index in measured else None,
            'test_instances': int(support[index]) if support is not None and index < len(support) else None,
        }
        for index, name in sorted(names.items())
    }
