from training.evaluate_showcase import iou, score_image


def test_box_overlap_and_disjoint():
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0


def test_duplicate_prediction_does_not_count_twice():
    truth = [{'class': 'Knife', 'bbox': [0, 0, 10, 10]}]
    predictions = [dict(truth[0], confidence=c) for c in (.9, .8)]
    assert score_image(truth, predictions, .55)['Knife'] == {'tp': 1, 'fp': 1, 'fn': 0}


def test_wrong_class_and_background_are_false_positives():
    truth = [{'class': 'Hammer', 'bbox': [0, 0, 10, 10]}]
    predictions = [{'class': 'Knife', 'bbox': [0, 0, 10, 10], 'confidence': .9}]
    result = score_image(truth, predictions, .55)
    assert result['Knife']['fp'] == 1
    assert result['Hammer']['fn'] == 1
    assert score_image([], predictions, .55)['Knife']['fp'] == 1


def test_below_threshold_prediction_is_missed_truth_not_false_positive():
    truth = [{'class': 'Hammer', 'bbox': [0, 0, 10, 10]}]
    assert score_image(truth, [dict(truth[0], confidence=.4)], .55)['Hammer'] == {'tp': 0, 'fp': 0, 'fn': 1}
