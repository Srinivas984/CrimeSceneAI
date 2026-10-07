from training.grounding_consensus import agreed_predictions


def test_agreement_requires_same_class_and_matching_location():
    gun = {'class': 'Handgun', 'confidence': .8, 'bbox': [10, 10, 30, 30]}
    wrong = {**gun, 'class': 'Hammer'}
    distant = {**gun, 'bbox': [100, 100, 120, 120]}
    joint = {**gun, 'confidence': .4}
    assert agreed_predictions([wrong, distant], [joint]) == []
    result = agreed_predictions([gun], [joint])
    assert result[0]['confidence'] == .8
    assert result[0]['joint_prompt_score'] == .4
    assert result[0]['agreement_iou'] == 1
