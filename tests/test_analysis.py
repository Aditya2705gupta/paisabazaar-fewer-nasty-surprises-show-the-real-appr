"""The disclosure's wording, fallback and replay, on small scenarios that differ from the main data (PLAN.md)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from analysis import cell_rate, replay, top_reason, users_per_arm, wording  # noqa: E402


def grades(rates, counts=(100, 100, 100, 100)):
    return pd.DataFrame({"coa_grade": ["Excellent", "Good", "Fair", "Poor"], "applications": counts, "approval_rate": rates})


def test_wording_is_banded_never_precise():
    assert wording(0.706) == "about 7 in 10 similar applicants were approved"
    assert wording(0.03) == "fewer than 1 in 10 similar applicants were approved"
    assert wording(0.97) == "almost all similar applicants were approved"
    assert "%" not in wording(0.5)


def test_scenario_everyone_excellent_changes_nothing():
    s = replay(grades([0.8, 0.5, 0.3, 0.1], counts=(1000, 0, 0, 0)))
    assert s["volume_change"] == 0 and abs(s["rate_with"] - s["rate_today"]) < 1e-12 and s["guardrail_ok"]


def test_scenario_everyone_poor_breaks_guardrail():
    s = replay(grades([0.8, 0.5, 0.3, 0.1], counts=(0, 0, 0, 1000)))
    assert s["volume_change"] < -0.05 and not s["guardrail_ok"]
    assert s["rate_with"] > s["rate_today"]  # those who still apply go to better-fit offers


def test_scenario_thin_cell_falls_back_to_grade_rate():
    cells = pd.DataFrame({"partner": ["Partner A"], "score_band": ["750+"], "existing_cards": ["3+"],
                          "applications": [12], "approval_rate": [0.0], "usual_grade": ["Good"]})
    rate, grade, source = cell_rate(cells, {"Good": 0.52}, "Partner A", "750+", "3+")
    assert (rate, grade, source) == (0.52, "Good", "grade")


def test_top_reason_names_the_weaker_factor():
    cells = pd.DataFrame({"partner": ["P"] * 4, "score_band": ["750+", "750+", "650-699", "650-699"],
                          "existing_cards": ["0", "3+", "0", "3+"], "applications": [100] * 4,
                          "approval_rate": [0.8, 0.7, 0.4, 0.3]})
    assert top_reason(cells, "P", "650-699", "0").startswith("A credit score of 650–699")
    assert top_reason(cells, "P", "750+", "0").startswith("Nothing")


def test_sample_size_grows_as_lift_shrinks():
    assert users_per_arm(0.44, 0.46) > users_per_arm(0.44, 0.50) > 0
