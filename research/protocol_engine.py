"""Registry-driven protocol execution infrastructure for P-TAB, P-TS, P-SEQ, P-REL, and P-NEST.

Provides protocol-native unit construction, leak-free 70/15/15 partitioning, typed/categorical and
parent-child relational featurizers, deterministic rule baselines, multi-operator synthetic
end-to-end evaluation, read-only partition planning, and fail-closed authorization gating.

Outside the scientific fingerprint (ADR-0001). Real-view detector execution is strictly gated by
an explicit owner authorization record AND S03 unit approval (#154 / D-13); while the experiment
freeze holds, ``APPROVED_UNITS`` contains only ``temporal_batch`` and real-data runs are refused.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import domain_rules as dru
import duplicate_rules as dup
import fault_protocols as fp
import ground_truth as gt
import injection_mechanisms as im
import injection_rows as ir
import injection_validation as iv
import injection_validation_units as uv
import numpy as np
import obs_failures as of
import pandas as pd
import representations as rep
import rule_baselines as rb
import unit_runner as ur
import unit_scoring as us

PROTOCOLS = ("P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST")
PROTOCOL_UNITS = {
    "P-TAB": "row",
    "P-TS": "time_window",
    "P-SEQ": "event_sequence",
    "P-REL": "relationship",
    "P-NEST": "nested_path",
}
SPLIT_FRACTIONS: tuple[float, float, float] = (0.70, 0.15, 0.15)
APPROVED_UNITS: frozenset[str] = frozenset({"temporal_batch"})
SCIENTIFIC_FREEZE_ACTIVE = True


@dataclass(frozen=True)
class PartitionSummary:
    """Counts produced by protocol-native 70/15/15 partitioning without exposing data values."""

    protocol: str
    unit: str
    total_units: int
    train_units: int
    validation_units: int
    test_units: int
    dropped_boundary_units: int = 0


class TypedTabFeaturizer:
    """P-TAB featurizer supporting numeric, categorical, missingness, and duplicate signals.

    Fits strictly on training rows so categorical-only C2a tables remain runnable without dropping
    categorical columns or leaking test category frequencies.
    """

    def __init__(self) -> None:
        self.numeric_cols: list[str] = []
        self.cat_cols: list[str] = []
        self.medians: dict[str, float] = {}
        self.cat_freqs: dict[str, dict[str, float]] = {}

    def fit(self, df: pd.DataFrame) -> TypedTabFeaturizer:
        if df.empty or len(df.columns) == 0:
            raise of.DataQualityFailure("P-TAB featurizer requires at least one row and column")
        self.numeric_cols = [
            c
            for c in df.columns
            if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
        ]
        self.cat_cols = [c for c in df.columns if c not in self.numeric_cols]
        self.medians = {}
        for col in self.numeric_cols:
            med = float(df[col].median()) if df[col].notna().any() else 0.0
            self.medians[col] = med
        self.cat_freqs = {}
        n = float(len(df))
        for col in self.cat_cols:
            counts = df[col].dropna().astype(str).value_counts()
            self.cat_freqs[col] = {str(k): float(v) / n for k, v in counts.items()}
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        cols: dict[str, np.ndarray] = {}
        for col in self.numeric_cols:
            series = pd.to_numeric(df[col], errors="coerce")
            cols[f"num__{col}"] = series.fillna(self.medians[col]).to_numpy(dtype=float)
        for col in self.cat_cols:
            freq_map = self.cat_freqs[col]
            raw = df[col]
            freqs = np.array(
                [0.0 if pd.isna(v) else freq_map.get(str(v), 0.0) for v in raw], dtype=float
            )
            unseen = np.array(
                [0.0 if pd.isna(v) else float(str(v) not in freq_map) for v in raw], dtype=float
            )
            cols[f"cat_freq__{col}"] = freqs
            cols[f"cat_unseen__{col}"] = unseen
        cols["meta__missing_count"] = df.isna().sum(axis=1).to_numpy(dtype=float)
        row_keys = [
            hashlib.sha256("|".join("" if pd.isna(v) else str(v) for v in row).encode()).hexdigest()
            for row in df.itertuples(index=False, name=None)
        ]
        counts = Counter(row_keys)
        cols["meta__duplicate_multiplicity"] = np.array(
            [float(counts[k] - 1) for k in row_keys], dtype=float
        )
        out = pd.DataFrame(cols, index=[str(i) for i in df.index])
        return out


class TabularConstraints:
    """P-TAB deterministic rule baseline over nulls, unseen categories, bounds, and duplicates."""

    def __init__(self, bounds_quantiles: tuple[float, float] = (0.001, 0.999)) -> None:
        self.bounds_quantiles = bounds_quantiles
        self.bounds: dict[str, tuple[float, float]] = {}
        self.allowed_cats: dict[str, set[str]] = {}
        self.non_null_cols: set[str] = set()
        self.fitted = False

    def fit(self, df: pd.DataFrame) -> TabularConstraints:
        if df.empty or len(df.columns) == 0:
            raise rb.RuleError("training table must be non-empty")
        lo_q, hi_q = self.bounds_quantiles
        self.bounds = {}
        self.allowed_cats = {}
        self.non_null_cols = {c for c in df.columns if not df[c].isna().any()}
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col]):
                lo, hi = df[col].quantile(lo_q), df[col].quantile(hi_q)
                if pd.notna(lo) and pd.notna(hi) and lo < hi:
                    self.bounds[col] = (float(lo), float(hi))
            else:
                self.allowed_cats[col] = set(df[col].dropna().astype(str))
        self.fitted = True
        return self

    def score(self, df: pd.DataFrame) -> pd.Series:
        if not self.fitted:
            raise rb.RuleError("TabularConstraints must be fitted before scoring")
        violations = np.zeros(len(df), dtype=float)
        for col in self.non_null_cols:
            if col in df.columns:
                violations += df[col].isna().to_numpy(dtype=float)
        for col, (lo, hi) in self.bounds.items():
            if col in df.columns:
                vals = pd.to_numeric(df[col], errors="coerce")
                violations += ((vals < lo) | (vals > hi)).fillna(False).to_numpy(dtype=float)
        for col, allowed in self.allowed_cats.items():
            if col in df.columns:
                raw = df[col]
                violations += np.array(
                    [0.0 if pd.isna(v) else float(str(v) not in allowed) for v in raw], dtype=float
                )
        row_keys = [
            hashlib.sha256("|".join("" if pd.isna(v) else str(v) for v in row).encode()).hexdigest()
            for row in df.itertuples(index=False, name=None)
        ]
        counts = Counter(row_keys)
        violations += np.array([float(counts[k] > 1) for k in row_keys], dtype=float)
        return pd.Series(violations, index=[str(i) for i in df.index], dtype=float)


class RelationalFeaturizer:
    """P-REL featurizer preserving parent-child structure, even on string-key-only link tables.

    ``include_oracle_fk`` defaults to False so learned detectors do not receive the declared FK
    boolean constraint in rule-versus-learned contrasts (unit_scoring.REFERENCE_CHECK_NOTE).
    """

    def __init__(self, key: str = "parent_id", include_oracle_fk: bool = False) -> None:
        self.key = key
        self.include_oracle_fk = include_oracle_fk
        self.child_num_cols: list[str] = []
        self.parent_num_cols: list[str] = []
        self.train_key_freq: dict[str, float] = {}
        self.child_medians: dict[str, float] = {}
        self.parent_medians: dict[str, float] = {}

    def fit(self, tables: dict[str, pd.DataFrame]) -> RelationalFeaturizer:
        child, parent = tables["child"], tables["parent"]
        if self.key not in child.columns or self.key not in parent.columns:
            raise of.DataQualityFailure(f"relational tables must contain key column {self.key!r}")
        self.child_num_cols = [
            c
            for c in child.columns
            if c != self.key
            and pd.api.types.is_numeric_dtype(child[c])
            and not pd.api.types.is_bool_dtype(child[c])
        ]
        self.parent_num_cols = [
            c
            for c in parent.columns
            if c != self.key
            and pd.api.types.is_numeric_dtype(parent[c])
            and not pd.api.types.is_bool_dtype(parent[c])
        ]
        n = max(1.0, float(len(child)))
        counts = child[self.key].dropna().astype(str).value_counts()
        self.train_key_freq = {str(k): float(v) / n for k, v in counts.items()}
        self.child_medians = {
            c: float(child[c].median()) if child[c].notna().any() else 0.0
            for c in self.child_num_cols
        }
        self.parent_medians = {
            c: float(parent[c].median()) if parent[c].notna().any() else 0.0
            for c in self.parent_num_cols
        }
        return self

    def transform(self, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
        child, parent = tables["child"], tables["parent"]
        cols: dict[str, np.ndarray] = {}
        for col in self.child_num_cols:
            cols[f"child__{col}"] = (
                pd.to_numeric(child[col], errors="coerce")
                .fillna(self.child_medians[col])
                .to_numpy(dtype=float)
            )
        child_keys = child[self.key].astype(str)
        batch_counts = Counter(child_keys)
        cols["rel__train_key_freq"] = np.array(
            [self.train_key_freq.get(k, 0.0) for k in child_keys], dtype=float
        )
        cols["rel__batch_key_degree"] = np.array(
            [float(batch_counts[k]) for k in child_keys], dtype=float
        )
        cols["rel__key_missing"] = child[self.key].isna().to_numpy(dtype=float)
        if self.parent_num_cols:
            p_lookup = (
                parent.assign(_k=parent[self.key].astype(str))
                .drop_duplicates(subset=["_k"])
                .set_index("_k")
            )
            for col in self.parent_num_cols:
                mapped = child_keys.map(p_lookup[col])
                cols[f"parent__{col}"] = (
                    pd.to_numeric(mapped, errors="coerce")
                    .fillna(self.parent_medians[col])
                    .to_numpy(dtype=float)
                )
        if self.include_oracle_fk:
            known = set(parent[self.key].dropna().astype(str))
            cols["reference_present"] = np.array(
                [float(pd.notna(v) and str(v) in known) for v in child[self.key]], dtype=float
            )
        return pd.DataFrame(cols, index=[str(i) for i in child.index])


def partition_units(
    protocol: str,
    data: Any,
    fractions: tuple[float, float, float] = SPLIT_FRACTIONS,
    window: int = ur.WINDOW,
) -> tuple[dict[str, Any], PartitionSummary]:
    """Split protocol-native data into leak-free train, validation, and test partitions."""
    if protocol not in PROTOCOL_UNITS:
        raise of.InapplicableFailure(f"unsupported protocol {protocol!r}")
    if not np.isclose(sum(fractions), 1.0) or any(f <= 0 for f in fractions):
        raise ValueError("partition fractions must be positive and sum to 1.0")

    if protocol == "P-TAB":
        keys = [str(i) for i in range(len(data))]
        split = fp.hash_partition(keys, fractions)
        parts = {
            "train": data.iloc[[int(k) for k in split["reference"]]].copy(),
            "validation": data.iloc[[int(k) for k in split["validation"]]].copy(),
            "test": data.iloc[[int(k) for k in split["test"]]].copy(),
        }
        return parts, PartitionSummary(
            protocol,
            "row",
            len(data),
            len(parts["train"]),
            len(parts["validation"]),
            len(parts["test"]),
        )

    if protocol == "P-TS":
        data = data.astype(float)  # injection writes floats; integer-typed series must accept them
        n_rows = len(data)
        c1 = int(n_rows * fractions[0])
        c2 = int(n_rows * (fractions[0] + fractions[1]))
        # Drop partial/straddling windows at split boundaries
        tr_end = (c1 // window) * window
        va_start = ((c1 + window - 1) // window) * window
        va_end = va_start + ((c2 - va_start) // window) * window
        te_start = ((c2 + window - 1) // window) * window
        te_end = te_start + ((n_rows - te_start) // window) * window
        parts = {
            "train": data.iloc[:tr_end].copy(),
            "validation": data.iloc[va_start:va_end].copy(),
            "test": data.iloc[te_start:te_end].copy(),
        }
        n_series = len(data.columns)
        total_w = (n_rows // window) * n_series
        tr_w = (len(parts["train"]) // window) * n_series
        va_w = (len(parts["validation"]) // window) * n_series
        te_w = (len(parts["test"]) // window) * n_series
        dropped = max(0, total_w - (tr_w + va_w + te_w))
        return parts, PartitionSummary(
            protocol, "time_window", total_w, tr_w, va_w, te_w, dropped_boundary_units=dropped
        )

    if protocol == "P-SEQ":
        keys = sorted(data)
        split = fp.hash_partition(keys, fractions)
        parts = {
            "train": {k: list(data[k]) for k in split["reference"]},
            "validation": {k: list(data[k]) for k in split["validation"]},
            "test": {k: list(data[k]) for k in split["test"]},
        }
        return parts, PartitionSummary(
            protocol,
            "event_sequence",
            len(keys),
            len(parts["train"]),
            len(parts["validation"]),
            len(parts["test"]),
        )

    if protocol == "P-REL":
        child = data["child"]
        parent = data["parent"]
        keys = [str(i) for i in range(len(child))]
        split = fp.hash_partition(keys, fractions)
        parts = {
            "train": {
                "parent": parent.copy(),
                "child": child.iloc[[int(k) for k in split["reference"]]].copy(),
            },
            "validation": {
                "parent": parent.copy(),
                "child": child.iloc[[int(k) for k in split["validation"]]].copy(),
            },
            "test": {
                "parent": parent.copy(),
                "child": child.iloc[[int(k) for k in split["test"]]].copy(),
            },
        }
        return parts, PartitionSummary(
            protocol,
            "relationship",
            len(child),
            len(parts["train"]["child"]),
            len(parts["validation"]["child"]),
            len(parts["test"]["child"]),
        )

    # P-NEST: hash partition whole records, preserving nested paths
    keys = [str(i) for i in range(len(data))]
    split = fp.hash_partition(keys, fractions)
    parts = {
        "train": [copy.deepcopy(data[int(k)]) for k in split["reference"]],
        "validation": [copy.deepcopy(data[int(k)]) for k in split["validation"]],
        "test": [copy.deepcopy(data[int(k)]) for k in split["test"]],
    }
    return parts, PartitionSummary(
        protocol,
        "nested_path",
        len(data),
        len(parts["train"]),
        len(parts["validation"]),
        len(parts["test"]),
    )


def plan_partitions(
    protocol: str, total_units: int, window: int = ur.WINDOW, profile: str = "registered"
) -> dict[str, Any]:
    """Read-only deterministic partition plan from structural unit counts (no data accessed)."""
    if protocol not in PROTOCOL_UNITS:
        raise of.InapplicableFailure(f"unsupported protocol {protocol!r}")
    if total_units < 1:
        return {
            "protocol": protocol,
            "unit": PROTOCOL_UNITS[protocol],
            "total_units": 0,
            "train": 0,
            "validation": 0,
            "test": 0,
            "non_empty": False,
        }
    fractions = get_profile(profile).fractions
    if protocol == "P-TS":
        n_win = total_units // window
        tr = int(n_win * fractions[0])
        va = int(n_win * fractions[1])
        te = max(0, n_win - tr - va - 2)  # reserve 2 boundary windows
    else:
        tr = int(total_units * fractions[0])
        va = int(total_units * fractions[1])
        te = total_units - tr - va
    return {
        "protocol": protocol,
        "unit": PROTOCOL_UNITS[protocol],
        "total_units": total_units,
        "train": tr,
        "validation": va,
        "test": te,
        "non_empty": tr > 0 and va > 0 and te > 0,
    }


SCOPE_PATH = (
    Path(__file__).resolve().parent.parent
    / "verification/evidence/scientific_scope/scope_registry.json"
)
SCOPABLE_PURPOSES = frozenset({"pilot", "exploratory", "descriptive", "sensitivity", "calibration"})


def load_scope(path: Path = SCOPE_PATH) -> tuple[dict[str, frozenset[str]], frozenset[str]]:
    """Per lifted purpose, its allowlisted groups, and the approved units (D-17); empty if invalid.

    ``confirmatory`` is never scopable here: the confirmatory holdout stays protected until D-15. A
    purpose without a non-empty group allowlist is not lifted.
    """
    try:
        record = json.loads(path.read_text())
        purposes, units = record["lifted_purposes"], record["approved_units"]
        allowed = record["allowed_groups"]
        if not (
            isinstance(purposes, list) and isinstance(units, list) and isinstance(allowed, dict)
        ):
            return {}, frozenset()
        lifted = {
            p: frozenset(allowed[p])
            for p in purposes
            if p in SCOPABLE_PURPOSES and isinstance(allowed.get(p), list) and allowed[p]
        }
        return lifted, frozenset(units) & set(PROTOCOL_UNITS.values())
    except (OSError, ValueError, KeyError, TypeError):
        return {}, frozenset()


def _bound_evidence(record: dict[str, Any], purpose: str, allowed: frozenset[str]) -> None:
    """A lifted purpose must be bound to an unaltered frozen panel and its exposure ledger."""
    root = SCOPE_PATH.parents[3]
    try:
        paths = record["evidence"][purpose]
        panel = json.loads((root / paths["panel"]).read_text())
        ledger = json.loads((root / paths["exposure_ledger"]).read_text())
        stated = panel.pop("panel_sha256")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise PermissionError(f"no readable evidence binding for {purpose}: {error!r}") from error
    actual = hashlib.sha256(json.dumps(panel, sort_keys=True).encode()).hexdigest()
    registered = paths.get("panel_sha256", record.get("panel_sha256"))
    if not stated == actual == registered:
        raise PermissionError(f"frozen panel digest mismatch for {purpose}")
    if allowed != frozenset(panel.get("groups", [])):
        raise PermissionError(f"allowlist differs from the frozen panel for {purpose}")
    if (
        ledger.get("panel_sha256") != actual
        or frozenset(ledger.get("exposed_groups", [])) != allowed
    ):
        raise PermissionError(f"exposure ledger diverges from the frozen panel for {purpose}")


def check_unit_authorization(
    authorization_path: Path | None,
    protocol: str,
    groups: list[str],
    *,
    approved_units: frozenset[str] = APPROVED_UNITS,
    freeze_active: bool = SCIENTIFIC_FREEZE_ACTIVE,
    purpose: str | None = None,
    scope_path: Path | None = None,
) -> None:
    """Fail-closed authorization gate protecting real views while the scientific freeze holds.

    A registry (``load_scope``) may lift the freeze for named purposes only; any other purpose or an
    unreadable registry, keeps the freeze.
    """
    if protocol not in PROTOCOL_UNITS:
        raise of.InapplicableFailure(f"unsupported protocol {protocol!r}")
    unit = PROTOCOL_UNITS[protocol]
    if freeze_active and purpose is not None:
        lifted, scoped_units = load_scope(scope_path or SCOPE_PATH)
        if purpose in lifted:
            _bound_evidence(
                json.loads((scope_path or SCOPE_PATH).read_text()), purpose, lifted[purpose]
            )
            outside = sorted(set(groups) - lifted[purpose])
            if outside:
                raise PermissionError(f"groups not allowlisted for {purpose}: {outside}")
            freeze_active = False
            approved_units = approved_units | scoped_units
    if freeze_active:
        raise PermissionError(
            f"scientific freeze is active: real-view execution for {protocol} ({unit}) is refused"
        )
    if unit not in approved_units:
        raise PermissionError(
            f"unit {unit!r} for {protocol} awaits S03 amendment approval (#154 / D-13)"
        )
    if authorization_path is None or not authorization_path.is_file():
        raise PermissionError("real-view execution requires an explicit --authorization JSON file")
    record = json.loads(authorization_path.read_text())
    if record.get("protocol") != protocol or record.get("unit") != unit:
        raise PermissionError(
            f"authorization covers {record.get('protocol')}/{record.get('unit')}, "
            f"not {protocol}/{unit}"
        )
    missing = sorted(set(groups) - set(record.get("groups", [])))
    if missing:
        raise PermissionError(f"groups not covered by authorization: {missing}")


def synthetic_fixture(protocol: str, seed: int, *, variant: str = "default") -> Any:
    """Seeded synthetic fixtures for standard and edge modalities (C2a categorical, C5 link)."""
    rng = np.random.default_rng(seed)
    if protocol == "P-TAB" and variant == "categorical_only":
        return pd.DataFrame(
            {
                "country": rng.choice(["FR", "DE", "ES", "IT"], size=100),
                "tier": rng.choice(["basic", "plus", "pro"], size=100),
                "channel": rng.choice(["web", "api", "batch", "cli"], size=100),
            }
        )
    if protocol == "P-REL" and variant == "string_keys_only":
        parent = pd.DataFrame({"parent_id": [f"P{i:02d}" for i in range(1, 21)]})
        str_refs = [f"P{int(i):02d}" for i in rng.integers(1, 21, size=100)]
        str_refs[:2] = ["P98", "P99"]
        return {
            "parent": parent,
            "child": pd.DataFrame({"parent_id": str_refs, "role": rng.choice(["a", "b"], 100)}),
        }
    if protocol == "P-TS":
        return pd.DataFrame(
            {"s0": rng.normal(0, 1, 24 * ur.WINDOW), "s1": rng.normal(5, 1, 24 * ur.WINDOW)}
        )
    if protocol == "P-SEQ":
        return ur._seq_make(rng)
    if protocol == "P-REL":
        parent = pd.DataFrame(
            {"parent_id": np.arange(1, 21), "parent_weight": rng.uniform(1, 50, size=20)}
        )
        int_refs = rng.integers(1, 21, size=100)
        int_refs[:2] = [90, 91]
        return {
            "parent": parent,
            "child": pd.DataFrame({"parent_id": int_refs, "qty": rng.uniform(1, 10, size=100)}),
        }
    if protocol == "P-NEST":
        return ur._nest_make(rng)
    return pd.DataFrame(
        {"amount": rng.uniform(1, 100, size=100), "category": rng.choice(["A", "B"], size=100)}
    )


def _featurize_protocol(
    protocol: str,
    train: Any,
    test: Any,
    preprocessing: str = "pooled",
    path: str = ur.PATH,
    representation: str = "typed",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if protocol == "P-TAB":
        ft = TypedTabFeaturizer() if representation == "typed" else rep.make(representation)
        ft = ft.fit(train)
        return ft.transform(train), ft.transform(test)
    if protocol == "P-TS":
        scaler = us.fit_series_scaler(train) if preprocessing == "series_scaled" else None
        return us.window_features(train, scaler=scaler), us.window_features(test, scaler=scaler)
    if protocol == "P-SEQ":
        ft_s = us.SequenceFeaturizer().fit(train)
        return ft_s.transform(train), ft_s.transform(test)
    if protocol == "P-REL":
        ft_r = RelationalFeaturizer().fit(train)
        return ft_r.transform(train), ft_r.transform(test)
    if protocol == "P-NEST":
        ft_n = us.PathFeaturizer().fit(train)
        if preprocessing == "path_scoped":
            if path not in ft_n.paths:
                raise of.InapplicableFailure(f"target path {path!r} absent from training records")
            ft_n.paths = [path]
        return ft_n.transform(train), ft_n.transform(test)
    raise of.InapplicableFailure(f"unsupported protocol {protocol!r}")


OPERATORS: dict[str, tuple[str, ...]] = {
    "P-TAB": (
        "registered",
        "scale",
        "shift",
        "disguised_missing",
        "misaligned_fields",
        "invalid_category",
        "malformed_format",
        *im.MECHANISMS,
    ),
    "P-TS": ("registered", "level_shift", "spike"),
    "P-SEQ": ("registered", "drop_event"),
    "P-REL": ("registered", "wrong_parent"),
    "P-NEST": ("registered", "type_change"),
}

# Operators that take no severity: the fault is a replacement or an exchange, not a magnitude.
SEVERITYLESS = frozenset(
    {
        "registered",
        "disguised_missing",
        "misaligned_fields",
        "invalid_category",
        "malformed_format",
        "wrong_parent",
        *(name for name, m in im.MECHANISMS.items() if m.severity is None),
    }
)
ROW_OPERATORS = {
    "disguised_missing": (ir.disguised_missing, 1),
    "misaligned_fields": (ir.misaligned_fields, 2),
}


TEXT_OPERATORS = {
    "invalid_category": ir.invalid_category,
    "malformed_format": ir.malformed_format,
}


MECHANISM_OPERATORS = {
    "shift_correlated": im.shift_correlated,
    "collective_shift": im.collective_shift,
    "missing_random": im.missing_random,
    "missing_conditional": im.missing_conditional,
    "duplicate_row": im.duplicate_row,
    "near_duplicate_row": im.near_duplicate_row,
    "order_violation": im.order_violation,
    "representation_variant": im.representation_variant,
    "text_typo": im.text_typo,
    "misaligned_fields_v2": im.misaligned_fields_v2,
    "embedded_value": im.embedded_value,
}


def _inject_mechanism(test_data: pd.DataFrame, faults: int, seed: int, operator: str, severity):
    """The additional tabular mechanisms; the label is the row id of each changed row."""
    function = MECHANISM_OPERATORS[operator]
    try:
        if im.MECHANISMS[operator].severity is None:
            out, rows = function(test_data, seed, faults)
        else:
            out, rows = function(test_data, seed, faults, severity)
    except ValueError as error:
        raise of.InapplicableFailure(f"{operator}: {error}") from None
    return out, sorted(str(r) for r in rows)


def _inject_text(test_data: pd.DataFrame, faults: int, seed: int, operator: str):
    """Faults in the text or categorical cells; the label is the row id of each changed row."""
    try:
        out, rows = TEXT_OPERATORS[operator](test_data, seed, faults)
    except ValueError as error:
        raise of.InapplicableFailure(f"{operator}: {error}") from None
    return out, sorted(str(r) for r in rows)


def _inject_rows(test_data: pd.DataFrame, faults: int, seed: int, operator: str):
    """D7 and D10 on the numeric columns; the label is the row id of each changed row."""
    function, needed = ROW_OPERATORS[operator]
    numeric = [
        c
        for c in test_data.columns
        if pd.api.types.is_numeric_dtype(test_data[c])
        and not pd.api.types.is_bool_dtype(test_data[c])
    ]
    if len(numeric) < needed:
        raise of.InapplicableFailure(
            f"{operator} needs {needed} numeric column(s), found {len(numeric)}"
        )
    try:
        changed, rows = function(test_data[numeric].astype(float), seed, faults)
    except ValueError as error:
        raise of.InapplicableFailure(f"{operator}: {error}") from None
    out = test_data.copy()
    out[numeric] = changed.astype({c: test_data[c].dtype for c in numeric}, errors="ignore")
    return out, sorted(str(r) for r in rows)


def _inject_wrong_parent(test_data: Any, faults: int, seed: int) -> tuple[Any, list[str]]:
    """Point resolving references at another existing parent: integrity still holds."""
    child = test_data["child"]
    keys = sorted(set(test_data["parent"]["parent_id"]))
    resolving = [i for i, v in enumerate(child["parent_id"]) if v in set(keys)]
    if len(keys) < 2 or faults > len(resolving):
        raise of.InapplicableFailure("wrong_parent needs two parents and enough resolving rows")
    rows = fp.choose_within(resolving, faults, seed)
    out = child.copy()
    column = out.columns.get_loc("parent_id")
    for i in rows:
        out.iloc[i, column] = keys[(keys.index(child["parent_id"].iloc[i]) + 1) % len(keys)]
    return {"parent": test_data["parent"].copy(), "child": out}, sorted(
        str(child.index[i]) for i in rows
    )


def _inject_test(
    protocol: str,
    test_data: Any,
    faults: int,
    seed: int,
    path: str = ur.PATH,
    operator: str = "registered",
    severity: float = 0.0,
) -> tuple[Any, list[str]]:
    if operator not in OPERATORS.get(protocol, ("registered",)):
        raise of.InapplicableFailure(f"operator {operator!r} not defined for {protocol}")
    if protocol == "P-TAB" and operator in MECHANISM_OPERATORS:
        return _inject_mechanism(test_data, faults, seed, operator, severity)
    if protocol == "P-TAB" and operator in TEXT_OPERATORS:
        return _inject_text(test_data, faults, seed, operator)
    if protocol == "P-TAB" and operator in ROW_OPERATORS:
        return _inject_rows(test_data, faults, seed, operator)
    if protocol == "P-TAB":
        numeric = [
            c
            for c in test_data.columns
            if pd.api.types.is_numeric_dtype(test_data[c])
            and not pd.api.types.is_bool_dtype(test_data[c])
            and test_data[c].nunique(dropna=True) > 1
        ]
        if numeric:
            reset = test_data.reset_index(drop=True)
            column = reset[numeric[0]]
            draw = fp.choose_within(list(range(len(reset))), faults, seed)
            if operator == "shift":
                effective = [i for i in range(len(reset)) if column.iloc[i] == column.iloc[i]]
            else:
                effective = [i for i in range(len(reset)) if column.iloc[i] == column.iloc[i] != 0]
            pool = None if set(draw) <= set(effective) else effective  # rule v2 fallback
            if operator == "shift":
                rows = fp.choose_within(pool or list(range(len(reset))), faults, seed)
                out = reset.copy()
                out[numeric[0]] = out[numeric[0]].astype(float)
                out.loc[out.index[rows], numeric[0]] += severity * float(column.std())
            else:
                factor = severity or 10.0
                out, rows = fp.inject_scale(reset, numeric[0], faults, factor, seed, pool)
            out.index = test_data.index
            return out, sorted(str(test_data.index[r]) for r in rows)
        out = test_data.copy()
        picks = fp.choose_within(list(range(len(out))), faults, seed)
        col = out.columns[0]
        for idx in picks:
            out.iloc[idx, out.columns.get_loc(col)] = "__INVALID_CODE__"
        return out, sorted(str(out.index[r]) for r in picks)
    if protocol == "P-TS":
        n_win = len(test_data) // ur.WINDOW
        pairs = [(str(c), w) for c in test_data.columns for w in range(n_win)]
        picks = fp.choose_within(list(range(len(pairs))), faults, seed)
        mid = ur.WINDOW // 2
        observed = {
            (str(c), w)
            for c in test_data.columns
            for w in np.flatnonzero(
                test_data[c]
                .notna()
                .to_numpy()[: n_win * ur.WINDOW]
                .reshape(n_win, ur.WINDOW)[:, mid]
                if operator == "spike"
                else test_data[c]
                .notna()
                .to_numpy()[: n_win * ur.WINDOW]
                .reshape(n_win, ur.WINDOW)
                .any(axis=1)
            )
        }
        if not all(pairs[i] in observed for i in picks):  # rule v2 fallback
            usable = [i for i, pair in enumerate(pairs) if pair in observed]
            picks = [usable[j] for j in fp.choose_within(list(range(len(usable))), faults, seed)]
        spread = {str(c): float(test_data[c].std()) or 1.0 for c in test_data.columns}
        out = test_data.copy()
        out.columns = [str(c) for c in out.columns]
        for i in picks:
            name, w = pairs[i]
            if operator == "spike":
                start, length, size = w * ur.WINDOW + mid, 1, (severity or 8.0) * spread[name]
            else:
                start, length, size = w * ur.WINDOW, ur.WINDOW, (severity or 6.0) * spread[name]
            out, _ = fp.inject_level_shift(out, name, start, length, size)
        return out, sorted(str(pairs[i]) for i in picks)
    if protocol == "P-SEQ" and operator == "drop_event":
        dropped = int(severity)
        if dropped != severity or dropped < 1:
            raise of.InapplicableFailure(
                "drop_event severity is a whole number of events, 1 or more"
            )
        usable = [n for n in sorted(test_data) if len(test_data[n]) > dropped]
        names = fp.choose_within(usable, faults, seed)
        out = copy.deepcopy(test_data)
        for name in names:
            start = seed % (len(out[name]) - dropped + 1)
            del out[name][start : start + dropped]
        return out, sorted(names)
    if protocol == "P-SEQ":
        names = fp.choose_within(sorted(test_data), faults, seed)

        def _swappable(name: str) -> bool:
            events = test_data[name]
            return (
                len(events) > 1
                and events[seed % (len(events) - 1)] != events[seed % (len(events) - 1) + 1]
            )

        if not all(_swappable(n) for n in names):  # rule v2 fallback
            usable = [n for n in sorted(test_data) if _swappable(n)]
            names = fp.choose_within(usable, faults, seed)
        out = copy.deepcopy(test_data)
        for name in names:
            out, _ = fp.swap_adjacent(out, name, seed % (len(out[name]) - 1))
        return out, sorted(names)
    if protocol == "P-REL" and operator == "wrong_parent":
        return _inject_wrong_parent(test_data, faults, seed)
    if protocol == "P-REL":
        reset_child = test_data["child"].reset_index(drop=True)
        child_out, rows, _ = fp.break_foreign_key(
            reset_child, "parent_id", set(test_data["parent"]["parent_id"]), faults, seed
        )
        child_out.index = test_data["child"].index
        return {"parent": test_data["parent"].copy(), "child": child_out}, sorted(
            str(test_data["child"].index[r]) for r in rows
        )
    if protocol == "P-NEST" and operator == "type_change":
        if severity != 1.0:
            raise of.InapplicableFailure("type_change has a single severity, 1")
        out, truth = fp.corrupt_path(test_data, path, "type", faults, seed)
        return out, sorted(str(t) for t in truth)
    if protocol == "P-NEST":
        out, truth = fp.corrupt_path(test_data, path, "remove", faults, seed)
        return out, sorted(str(t) for t in truth)
    raise of.InapplicableFailure(f"unsupported protocol {protocol!r}")


def _differs(a: Any, b: Any) -> bool:
    if isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b):
        return False
    return bool(a != b)


def injected_units_changed(protocol: str, before: Any, after: Any, truth: list[str]) -> bool:
    """True if every labelled unit actually differs after injection (a no-op is a failure)."""
    try:
        return _all_changed(protocol, before, after, truth)
    except KeyError:
        return False  # a label outside the units cannot be a changed unit


def _all_changed(protocol: str, before: Any, after: Any, truth: list[str]) -> bool:
    if protocol == "P-TAB":
        index = {str(i): i for i in before.index}
        return all(
            any(
                _differs(x, y)
                for x, y in zip(before.loc[index[t]], after.loc[index[t]], strict=True)
            )
            for t in truth
        )
    if protocol == "P-TS":
        n_win = len(before) // ur.WINDOW
        changed = set()
        for name in before.columns:
            moved = ~np.isclose(
                before[name].to_numpy(float)[: n_win * ur.WINDOW],
                after[str(name)].to_numpy(float)[: n_win * ur.WINDOW],
                equal_nan=True,
            )
            for w in np.flatnonzero(moved.reshape(n_win, ur.WINDOW).any(axis=1)):
                changed.add(str((str(name), int(w))))
        return set(truth) <= changed
    if protocol == "P-SEQ":
        return all(before[t] != after[t] for t in truth)
    if protocol == "P-REL":
        index = {str(i): i for i in before["child"].index}
        return all(
            any(
                _differs(x, y)
                for x, y in zip(
                    before["child"].loc[index[t]], after["child"].loc[index[t]], strict=True
                )
            )
            for t in truth
        )
    return sum(a != b for a, b in zip(before, after, strict=True)) >= len(truth)


def _validate_injection(protocol, operator, before, after, truth, severity, requested):
    """Independent ground-truth validation of an injection (None without a validator)."""
    if protocol != "P-TAB":
        return uv.validate_units(
            protocol, operator, before, after, truth, severity, requested, ur.WINDOW
        )
    name = operator
    if operator in ("registered", "scale", "shift"):
        if not im.usable_numeric(before):
            return None  # the engine's fallback for a table without a numeric column
        name = "scale" if operator == "registered" else operator
    return iv.validate(name, before, after, truth, severity, requested)


MIN_TEST_UNITS = 1000
MIN_POSITIVES = 20
MIN_ALERTS = 10


@dataclass(frozen=True)
class Profile:
    """Split, budget and floors of a run. Results of different profiles are never pooled."""

    fractions: tuple[float, float, float]
    budget: float
    min_test_units: int
    min_positives: int
    min_alerts: int


PROFILES: dict[str, Profile] = {
    "registered": Profile(SPLIT_FRACTIONS, 0.01, MIN_TEST_UNITS, MIN_POSITIVES, MIN_ALERTS),
    # Exploratory extension for sources below the registered size floor: a wider test share and a
    # 10 percent budget keep at least 10 alerts on 100 test units. Never used for confirmation.
    "small_source": Profile((0.5, 0.1, 0.4), 0.10, 100, 10, 10),
}


def get_profile(name: str) -> Profile:
    if name == "registered":  # read the module constants at call time
        return Profile(SPLIT_FRACTIONS, 0.01, MIN_TEST_UNITS, MIN_POSITIVES, MIN_ALERTS)
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError(f"unknown profile {name!r}; expected one of {sorted(PROFILES)}") from None


def registered_positives(test_units: int, budget: float, profile: str = "registered") -> int:
    """Injected positives under the profile's rule: max(floor, k); below the floors, refuse."""
    rule = get_profile(profile)
    k = us.alert_count(test_units, budget)
    if test_units < rule.min_test_units or k < rule.min_alerts:
        raise of.InapplicableFailure(
            f"below_floor: {test_units} units, k={k}; "
            f"need >= {rule.min_test_units} and {rule.min_alerts}"
        )
    return max(rule.min_positives, k)


def meets_floor(protocol: str, total_units: int, profile: str = "registered") -> bool:
    """Whether a source of ``total_units`` protocol units passes the profile's floors."""
    rule = get_profile(profile)
    test = plan_partitions(protocol, total_units, profile=profile)["test"]
    return test >= rule.min_test_units and us.alert_count(test, rule.budget) >= rule.min_alerts


RULE_SETS = (
    "train_constraints",
    "ge_generic",
    "domain_oracle",
    "duplicate_batch",
    "duplicate_history",
)


def _tabular_rule_scores(rule_set: str, fit_part: Any, injected: Any, domain: Any) -> pd.Series:
    if rule_set == "domain_oracle":
        return dru.DomainOracleRules(domain).fit().score(injected)
    if rule_set == "ge_generic":
        from etl_benchmark.quality.gx import GreatExpectationsDetector

        scores = GreatExpectationsDetector().fit(fit_part).score(injected)
        return pd.Series(scores.to_numpy(dtype=float), index=[str(i) for i in injected.index])
    if rule_set.startswith("duplicate_"):
        scope = rule_set.removeprefix("duplicate_")
        return dup.DuplicateDistance(scope).fit(fit_part).score(injected)
    return TabularConstraints().fit(fit_part).score(injected)


def _detector_audit(detector: Any, scores: pd.Series) -> dict[str, Any]:
    """Settings (with the convergence flag, when there is one) and the count of non-finite scores.

    A non-finite score is reported, never dropped."""
    settings = detector.settings() if hasattr(detector, "settings") else None
    return {
        "non_finite_scores": int((~np.isfinite(scores.to_numpy(dtype=float))).sum()),
        "settings": None if settings is None else json.loads(json.dumps(settings, default=str)),
    }


def evaluate_data(
    protocol: str,
    raw: Any,
    make_detector: Callable[[], Any] | None = None,
    *,
    seed: int = 0,
    faults: int = 2,
    budget: float = 0.15,
    use_rule_baseline: bool = False,
    path: str = ur.PATH,
    operator: str = "registered",
    severity: float = 0.0,
    preprocessing: str = "pooled",
    profile: str = "registered",
    fit_cap: int = 0,
    representation: str = "typed",
    rule_set: str = "train_constraints",
    prevalence: float = 0.0,
    contamination: float = 0.0,
    label_definition: str = "intended",
) -> dict[str, Any]:
    """Partition -> post-split inject -> fit -> score -> budget evaluation on protocol-shaped data.

    ``fit_cap`` > 0 fits the detector on a seeded sample of at most that many featurized training
    rows (the sample of a smaller cap is a subset of that of a larger one for the same seed); the
    scored rows are untouched.

    ``representation`` (P-TAB, learned detectors) is ``typed`` (the engine featurizer),
    ``numeric_only`` or ``encoded``; ``rule_set`` (P-TAB, rule baseline) is ``train_constraints``
    (rules from the training rows), ``ge_generic`` (a generic Great Expectations suite fitted on the
    training rows) or ``domain_oracle`` (constraints read from the complete clean table, which is
    more information than the training rows hold).

    P-TAB only: ``prevalence`` > 0 injects that share of the test rows instead of ``faults``;
    ``contamination`` > 0 injects that share of the training rows with the same operator, under a
    separate seed (the validation partition is fitted on by nothing, so it is never contaminated);
    ``label_definition`` ``effective`` keeps only the labelled rows that actually changed.

    Returns the metrics plus ``detail`` (scores, truth, alerts) for artifact persistence.
    """
    if faults < 0:
        raise of.DataQualityFailure("faults must be at least 1")
    if representation not in rep.REPRESENTATIONS:
        raise ValueError(f"representation must be one of {rep.REPRESENTATIONS}")
    if rule_set not in RULE_SETS:
        raise ValueError(f"rule_set must be one of {RULE_SETS}")
    if protocol != "P-TAB" and (representation != "typed" or rule_set != "train_constraints"):
        raise of.InapplicableFailure("representation and rule set apply to P-TAB only")
    if use_rule_baseline and representation != "typed":
        raise of.InapplicableFailure("a rule baseline has no representation")
    if not use_rule_baseline and rule_set != "train_constraints":
        raise of.InapplicableFailure("a rule set applies to the rule baseline only")
    if not (0 <= prevalence < 1 and 0 <= contamination < 1):
        raise ValueError("prevalence and contamination lie in [0, 1)")
    if label_definition not in gt.LABEL_DEFINITIONS:
        raise ValueError(f"label_definition must be one of {gt.LABEL_DEFINITIONS}")
    factors = bool(prevalence or contamination or label_definition != "intended")
    if factors and protocol != "P-TAB":
        raise of.InapplicableFailure("prevalence, contamination and labels apply to P-TAB only")
    if prevalence and faults:
        raise ValueError("give a prevalence or a fault count, not both")
    if contamination and rule_set == "domain_oracle":
        raise of.InapplicableFailure("the domain oracle reads the clean table, not training rows")
    parts, summary = partition_units(protocol, raw, get_profile(profile).fractions)
    if prevalence:
        registered_positives(summary.test_units, budget, profile)  # the size floor still holds
        faults = max(1, int(round(prevalence * summary.test_units)))
    if faults == 0:
        faults = registered_positives(summary.test_units, budget, profile)
    audit: dict[str, Any] = {}
    train_before = copy.deepcopy(parts["train"])
    test_before = copy.deepcopy(parts["test"])
    injected, truth = _inject_test(protocol, parts["test"], faults, seed, path, operator, severity)
    injected_again, truth_again = _inject_test(
        protocol, parts["test"], faults, seed, path, operator, severity
    )
    deterministic = truth == truth_again and ur._same(injected, injected_again)
    input_unmodified = ur._same(test_before, parts["test"]) and ur._same(
        train_before, parts["train"]
    )
    requested = faults
    intended = len(truth)
    if label_definition == "effective":
        truth = gt.effective_rows(test_before, injected, truth)
    contaminated: list[str] = []
    contamination_checks: dict[str, bool] = {}
    if contamination:
        clean = parts["train"]
        count = max(1, int(round(contamination * len(clean))))
        # a separate stream: the training faults never reuse the test draw
        dirty, contaminated = _inject_test(
            protocol, clean, count, (seed + 104_729) % 2**32, path, operator, severity
        )
        contamination_checks["contamination_effective"] = bool(contaminated) and (
            injected_units_changed(protocol, clean, dirty, contaminated)
        )
        parts["train"] = dirty
    if use_rule_baseline:
        if protocol == "P-TAB":
            fit_part = parts["train"]
            if 0 < fit_cap < len(fit_part):
                fit_part = fit_part.sample(n=fit_cap, random_state=seed)
            scores = _tabular_rule_scores(rule_set, fit_part, injected, raw)
        elif protocol == "P-SEQ":
            scores = rb.SequenceConstraints().fit(parts["train"]).score(injected)
        elif protocol == "P-REL":
            child_idx = injected["child"].index
            raw_scores = rb.ForeignKeyIntegrity().fit(parts["train"]).score(injected)
            scores = pd.Series(
                raw_scores.to_numpy(), index=[str(i) for i in child_idx], dtype=float
            )
        elif protocol == "P-NEST":
            scores = rb.SchemaPathRules().fit(parts["train"]).score(injected)
        else:
            raise of.InapplicableFailure(f"no dedicated constraint rule for {protocol}")
    else:
        if make_detector is None:
            raise ValueError("make_detector is required when use_rule_baseline is False")
        train_x, test_x = _featurize_protocol(
            protocol, parts["train"], injected, preprocessing, path, representation
        )
        fit_x = (
            train_x.sample(n=fit_cap, random_state=seed) if 0 < fit_cap < len(train_x) else train_x
        )
        detector = make_detector().fit(fit_x)
        scores = detector.score(test_x)
        audit = _detector_audit(detector, scores)
        audit["features"] = int(train_x.shape[1])
        if fit_cap:
            audit["fit"] = {"cap": fit_cap, "train_rows": len(train_x), "fit_rows": len(fit_x)}
    if protocol == "P-NEST":
        target_ids = [str((i, path)) for i in range(len(injected))]
        scores = scores.loc[target_ids]
    k = us.alert_count(len(scores), budget)
    alerts = us.select_alerts(scores, k)
    checks = {
        "input_unmodified": input_unmodified,
        "deterministic": deterministic,
        "truth_inside_test_units": set(truth) <= set(scores.index),
        "fault_count": intended == requested and bool(truth),
        "injection_effective": injected_units_changed(protocol, test_before, injected, truth),
        "non_empty_partitions": summary.train_units > 0
        and summary.validation_units > 0
        and summary.test_units > 0,
    }
    checks.update(contamination_checks)
    validation = _validate_injection(
        protocol, operator, test_before, injected, truth, severity, len(truth)
    )
    legacy_failed: list[str] = []
    if validation is not None and operator in im.MECHANISMS:
        checks["injection_validated"] = validation.passed
    elif validation is not None and not validation.passed:
        legacy_failed = validation.failed  # a historical operator is reported, never refused
    if not all(checks.values()):
        failed = [name for name, ok in checks.items() if not ok]
        raise of.ProcessingFailure(f"{protocol} evaluation failed: {', '.join(failed)}")
    return {
        **({"detector_audit": audit} if audit else {}),
        "protocol": protocol,
        "unit": PROTOCOL_UNITS[protocol],
        "partitions": asdict(summary),
        "units_scored": len(scores),
        "positives": len(truth),
        "k": k,
        "recall_at_k": us.recall_at_k(alerts, truth),
        "max_recall": us.max_recall(k, len(truth)),
        "checks": checks,
        **({"injection_validation_failed": legacy_failed} if legacy_failed else {}),
        "metrics": gt.metrics(scores, truth, list(alerts)),
        **(
            {
                "factors": {
                    "prevalence": prevalence,
                    "contamination": contamination,
                    "label_definition": label_definition,
                    "intended_positives": intended,
                    "effective_positives": len(truth),
                    "contaminated_training_rows": len(contaminated),
                    "contaminated_validation_rows": 0,
                    "calibration": "none: the alerts are the top of the budget",
                }
            }
            if factors
            else {}
        ),
        "detail": {"scores": scores, "truth": list(truth), "alerts": list(alerts)},
    }


def evaluate_synthetic(
    protocol: str,
    make_detector: Callable[[], Any] | None = None,
    *,
    seed: int = 0,
    faults: int = 2,
    budget: float = 0.15,
    variant: str = "default",
    use_rule_baseline: bool = False,
) -> dict[str, Any]:
    """Run full synthetic partition -> post-split inject -> fit -> score -> budget evaluation."""
    if faults < 1:
        raise of.DataQualityFailure("faults must be at least 1")
    raw = synthetic_fixture(protocol, seed, variant=variant)
    result = evaluate_data(
        protocol,
        raw,
        make_detector,
        seed=seed,
        faults=faults,
        budget=budget,
        use_rule_baseline=use_rule_baseline,
    )
    result.pop("detail")
    result["variant"] = variant
    result["synthetic"] = True
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("synthetic-check", "plan", "run"))
    parser.add_argument("--protocol", choices=PROTOCOLS, default="P-TAB")
    parser.add_argument("--units", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--groups", nargs="*", default=[])
    return parser


def main(argv: list[str] | None = None) -> int:
    tokens = list(sys.argv[1:] if argv is None else argv)
    if tokens[:1] == ["run"]:
        import unit_executor

        return unit_executor.main(["--mode", "real", *tokens[1:]])
    args = build_parser().parse_args(tokens)
    if args.command == "plan":
        print(json.dumps(plan_partitions(args.protocol, args.units), indent=1, sort_keys=True))
        return 0
    from etl_benchmark.quality.rules import ZScoreDetector

    results = [
        evaluate_synthetic(p, ZScoreDetector, seed=args.seed)
        if p == "P-TS"
        else evaluate_synthetic(p, seed=args.seed, use_rule_baseline=True)
        for p in PROTOCOLS
    ]
    print(json.dumps({"synthetic": True, "results": results}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
