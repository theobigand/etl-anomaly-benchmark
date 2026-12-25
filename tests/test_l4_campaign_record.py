"""The recorded L4 measurement reconciles with the policy and with its own arithmetic."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/thesis-remediation/evidence/l4-campaign-2026-11-13/final-measurement.json"
REPORT = ROOT / "docs/thesis-remediation/L4_CAMPAIGN_REPORT_2026-11-13.md"
POLICY = ROOT / "verification/mutation_risk_policy.json"
RESOLVED = ("killed", "survived")
# Units classified after the 2026-11-13 measurement are measured in their own record; the historical
# measurement is not restamped.
SUPPLEMENTS = (
    ROOT / "docs/thesis-remediation/evidence/focused-aiops-reliability-2026-12-24/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-incident-2026-12-24/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-hybrid-followup-2026-12-24/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-fast-shards-2026-12-23/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence"
    / "focused-reclassification-2026-12-23"
    / "measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-refresh-2026-12-23/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-reference-scenario-2026-12-22/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-comparison-conditions-2026-12-21/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-injection-rows-2026-12-11/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-e4-modules-2026-12-06/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-x1-analysis-a1-2026-12-11/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-fusion-analysis-2026-12-05/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-corpus-disposition-2026-12-05/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-extension-analysis-2026-12-05/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-group-coverage-matrix-2026-12-05/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-new-modules-2026-11-19/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-train-only-replays-2026-11-19/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-coverage-extensions-2026-11-20/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-utilization-ledger-2026-11-26/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-statistical-remediation-2026-11-27"
    / "measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-elt-duckdb-2026-11-27" / "measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-site-export-2026-12-19/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-site-studies-2026-12-21/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-equivalence-comparison-2026-12-19/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-dbt-runner-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-log-templates-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-portfolio-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-case-study-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-aiops-replay-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-aiops-feasibility-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-telemetry-alignment-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-dashboard-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-root-cause-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-incident-correlation-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-operational-baselines-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-leakage-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-incident-catalog-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-operational-features-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-telemetry-archive-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-kpi-catalog-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-operational-models-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-pg-relational-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-ge-validation-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-backend-benchmark-2026-11-28/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-data-observability-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-spark-elt-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-pipeline-faults-2026-11-28/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-elt-pipeline-2026-11-28/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-exposure-inventory-2026-11-27"
    / "measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-obs-logging-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-obs-events-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-roadmap-tasks-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-obs-redaction-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-obs-lifecycle-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-obs-failures-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-unit-pilot-panel-2026-11-26/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-compatibility-model-2026-11-26/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-unit-dry-run-2026-11-27/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-unit-runner-2026-11-27/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-mlflow-link-2026-11-27/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-operational-corpus-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-operational-nlp-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-multimodal-fusion-2026-11-29/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-publication-facts-2026-11-29/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-corpus-utilization-2026-11-30/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-openalex-nested-2026-12-02/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-operational-performance-2026-12-05"
    / "measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-trace-propagation-2026-12-22/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-dataset-inventory-2026-12-22/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-job-telemetry-2026-12-22/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-warehouse-2026-12-22/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-warehouse-metrics-2026-12-22/measurement.json",
    ROOT
    / "docs/thesis-remediation/evidence/focused-platform-connectors-2026-12-22/measurement.json",
    ROOT / "docs/thesis-remediation/evidence/focused-aiops-2026-12-23/measurement.json",
)


def supplementary_modules():
    modules = {}
    for path in SUPPLEMENTS:
        added = json.loads(path.read_text())["modules"]
        assert not set(modules) & set(added), path
        modules.update(added)
    return modules


@pytest.fixture(scope="module")
def record():
    return json.loads(EVIDENCE.read_text())


@pytest.fixture(scope="module")
def policy():
    return json.loads(POLICY.read_text())


def test_the_two_records_hold_exactly_the_classified_units_with_their_current_levels(
    record, policy
):
    supplement = supplementary_modules()
    assert not set(record["modules"]) & set(supplement)
    # the record is historical: a module removed since the campaign stays in it
    current = {p: u for p, u in {**record["modules"], **supplement}.items() if (ROOT / p).exists()}
    assert set(current) == set(policy["units"])
    for path, unit in current.items():
        assert unit["level"] == policy["units"][path]["level"], path
        assert unit["threshold"] == policy["thresholds"][unit["level"]], path


def test_every_unit_of_the_supplementary_record_meets_its_threshold():
    for path, unit in supplementary_modules().items():
        assert unit["killed"] + unit["survived"] == unit["eligible"], path
        assert unit["killed"] * 100 >= unit["threshold"] * unit["eligible"], path


def test_every_unit_accounts_for_each_of_its_mutants_exactly_once(record):
    for path, unit in record["modules"].items():
        assert sum(unit["counts"].values()) == unit["eligible"], path
        assert unit["killed"] == unit["counts"].get("killed", 0), path
    assert sum(u["eligible"] for u in record["modules"].values()) == record["mutants"]
    assert sum(u["killed"] for u in record["modules"].values()) == record["killed"]


def test_each_status_follows_the_integer_rule_and_never_hides_an_unresolved_mutant(record):
    for path, unit in record["modules"].items():
        counts, total = unit["counts"], unit["eligible"]
        unresolved = sum(n for key, n in counts.items() if key not in RESOLVED)
        adjusted = total - len(unit["accepted_equivalents"])
        if not total:
            expected = "NO_MUTANTS" if unit["status"] == "NO_MUTANTS" else "INCOMPLETE"
        elif unresolved:
            expected = "INCOMPLETE"
        elif unit["killed"] * 100 >= unit["threshold"] * total:
            expected = "PASS_RAW"
        elif adjusted and unit["killed"] * 100 >= unit["threshold"] * adjusted:
            expected = "PASS_ADJUSTED"
        else:
            expected = "FAIL"
        assert unit["status"] == expected, path


def test_a_unit_without_mutants_declares_a_technical_reason_in_the_policy(record, policy):
    for path, unit in record["modules"].items():
        if unit["status"] == "NO_MUTANTS":
            assert "no_mutants" in policy["units"][path], path


def test_the_summary_and_the_report_tables_equal_the_unit_records(record):
    counted = {}
    for unit in record["modules"].values():
        counted[unit["status"]] = counted.get(unit["status"], 0) + 1
    assert counted == record["summary"]
    text = REPORT.read_text()
    for level in ("L2", "L3", "L4"):
        units = [u for u in record["modules"].values() if u["level"] == level]
        passed = sum(u["status"] in ("PASS_RAW", "PASS_ADJUSTED") for u in units)
        failed = sum(u["status"] == "FAIL" for u in units)
        other = len(units) - passed - failed
        row = rf"\| {level} \| {len(units)} \| {passed} \| {failed} \| {other} \| "
        assert re.search(
            row + rf"{sum(u['killed'] for u in units)}/{sum(u['eligible'] for u in units)} \|", text
        )


def test_the_equivalence_exclusions_used_are_a_subset_of_the_accepted_owner_records(record):
    live = json.loads((ROOT / "verification/mutation_equivalence.json").read_text())["records"]
    accepted = {r["id"] for r in live if r["verdict"] == "accepted"}
    for unit in record["modules"].values():
        assert set(unit["accepted_equivalents"]) <= accepted
