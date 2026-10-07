from backend.api.demo_scene import _filter_analysis_observations


def test_derived_audit_observations_are_not_normal_evidence():
    observations = [{'id':'E-001','confidence':.298,'low_confidence':True},
                    {'id':'E-005','confidence':.664,'low_confidence':False}]
    assert _filter_analysis_observations(observations) == [observations[1]]
    assert _filter_analysis_observations(observations, True) == observations
    assert len(observations) == 2  # originals are retained for audit


def test_older_report_without_flag_uses_existing_confidence_policy():
    assert _filter_analysis_observations([{'confidence':.298}]) == []
    assert _filter_analysis_observations([{'confidence':.55}]) == [{'confidence':.55}]
