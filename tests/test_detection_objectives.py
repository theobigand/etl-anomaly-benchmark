import numpy as np

from tools import detection_objectives as study


def test_an_onset_only_alert_is_an_event_but_not_a_state():
    label = np.zeros(100, bool)
    label[20:60] = True
    alert = np.zeros(100, bool)
    alert[20] = True
    found = study.measure(alert, study.episodes(label))
    assert found["event"] == [1.0] and found["onset"] == [1.0]
    assert found["state"] == [1 / 40] and found["late_state"] == [0.0]
    assert found["recovery"] == []


def test_recovery_and_chance_of_an_always_alerting_detector():
    label = np.zeros(100, bool)
    label[20:60] = True
    always = np.ones(100, bool)
    out = study.run([(always, label)], np.random.default_rng(0))
    assert out["recovery"] == 0.0
    assert out["event"] == 1.0 and out["event_above"] == 0.0 and out["state_above"] == 0.0
    assert out["false_rows"] == 1.0
