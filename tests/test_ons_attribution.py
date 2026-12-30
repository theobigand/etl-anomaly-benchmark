import numpy as np

from tools.ons_attribution import classify


def test_a_violation_counts_as_specific_only_when_it_clears_on_the_corrected_value():
    faulty = np.array(["unavailable", "preserved", "broken", "broken", "broken"])
    corrected = np.array(["preserved", "preserved", "preserved", "broken", "unavailable"])
    assert classify(faulty, corrected) == {
        "no relation": 1,
        "every relation true": 1,
        "broken, clears when corrected": 1,
        "broken, also when corrected": 1,
        "broken, corrected value not testable": 1,
    }
