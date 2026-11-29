"""Classical local operational NLP on synthetic pipeline logs (#172).

Evaluates log classification, historical incident similarity retrieval, and unsupervised log
clustering on the v2 multimodal synthetic operational corpus using deterministic local
scikit-learn TF-IDF models and non-ML baselines only (no LLMs, no Ollama, no external APIs).

All vocabularies, template miners, scalers, and models are fitted strictly on training episodes.
Exploratory synthetic engineering evaluation only; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import leakage
import log_templates as lt
import numpy as np
import operational_corpus as oc
import operational_features as of
from sklearn.cluster import AgglomerativeClustering, MiniBatchKMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    adjusted_rand_score,
    completeness_score,
    f1_score,
    homogeneity_score,
    normalized_mutual_info_score,
    silhouette_score,
)
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.svm import LinearSVC

_UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
_TS_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?\b")
_HEX_RE = re.compile(r"\b(?:0x)?[0-9a-fA-F]{8,}\b")
_PATH_RE = re.compile(r"(?:/[\w.\-]+){2,}(?::\d+)?")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?(?:s|ms|%)?\b")

_KEYWORD_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("timeout", ("deadline", "timer", "rpc", "stalled")),
    ("retry_storm", ("retry", "backoff", "re-queueing", "bounce")),
    ("delay", ("slowly", "prolonged", "extended")),
    ("unavailability", ("unreachable", "503", "refused tcp", "offline")),
    ("resource_pressure", ("memoryerror", "oom", "allocator", "rss")),
    ("dependency_failure", ("upstream", "502", "brokenpipeerror", "producer")),
    ("transformation_error", ("sql", "duckdb", "planner", "cast")),
    ("relational_integrity_failure", ("integrityerror", "unique key", "referential", "orphan")),
    ("constraint_violation", ("validation", "expectation", "out-of-bounds")),
    ("progressive_degradation", ("gc pause", "declining", "gradual")),
    ("cascading_failure", ("downstream", "dependent", "secondary")),
    ("concurrent_incidents", ("sibling", "dual fault", "simultaneous")),
    ("ambiguous_cause", ("generic wrapper", "unclassified", "indeterminate")),
    ("benign_warning", ("deprecation", "cache miss", "fallback")),
    ("failure", ("runtimeerror", "exited code 1", "fatal abort")),
)


def preprocess_log_text(raw: str) -> str:
    """Fold multiline logs/stack traces and mask dynamic tokens deterministically."""
    if not raw or not raw.strip():
        return "<EMPTY_LOG>"
    text = " ".join(part.strip() for part in raw.splitlines() if part.strip())
    text = _UUID_RE.sub("<UUID>", text)
    text = _TS_RE.sub("<TS>", text)
    text = _PATH_RE.sub("<PATH>", text)
    text = _HEX_RE.sub("<HEX>", text)
    text = _NUM_RE.sub("<NUM>", text)
    return text


def fit_vectorizer(
    train_texts: Sequence[str],
    *,
    analyzer: str = "word",
    ngram_range: tuple[int, int] = (1, 2),
) -> TfidfVectorizer:
    """Fit a deterministic TF-IDF vectorizer strictly on training texts."""
    if not train_texts:
        raise ValueError("train_texts must be non-empty")
    kwargs: dict[str, Any] = {
        "analyzer": analyzer,
        "ngram_range": ngram_range,
        "lowercase": True,
        "sublinear_tf": True,
        "max_features": 3000,
    }
    if analyzer == "word":
        kwargs["token_pattern"] = r"(?u)<[A-Z_]+>|\b\w+\b"
    vec = TfidfVectorizer(**kwargs)
    vec.fit(list(train_texts))
    return vec


def _keyword_predict(texts: Sequence[str], fallback: str) -> list[str]:
    preds = []
    for text in texts:
        low = text.lower()
        hit = fallback
        for label, words in _KEYWORD_RULES:
            if any(w in low for w in words):
                hit = label
                break
        preds.append(hit)
    return preds


def _stable_predict(clf: Any, mat: Any) -> list[str]:
    """Predict labels from 6-decimal rounded decision_function scores for CPU-invariant ties."""
    scores = np.round(np.asarray(clf.decision_function(mat), dtype=float), 6)
    classes = list(clf.classes_)
    return [str(classes[int(scores[i].argmax())]) for i in range(len(scores))]


def _cls_metrics(y_true: Sequence[str], y_pred: Sequence[str]) -> dict[str, float]:
    return {
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(
            float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
    }


def retrieve_similar(
    library: Sequence[Mapping[str, Any]],
    queries: Sequence[Mapping[str, Any]],
    *,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Retrieve top-k similar historical incidents from train library, excluding query episode."""
    lib_texts = [preprocess_log_text(str(d["text"])) for d in library]
    q_texts = [preprocess_log_text(str(d["text"])) for d in queries]
    vec = fit_vectorizer(lib_texts, analyzer="word", ngram_range=(1, 2))
    lib_mat = vec.transform(lib_texts)
    q_mat = vec.transform(q_texts)
    sims = cosine_similarity(q_mat, lib_mat)
    results = []
    for qi, q in enumerate(queries):
        order = sorted(range(len(library)), key=lambda idx: -round(float(sims[qi, idx]), 8))
        picked_ids: list[str] = []
        picked_labels: list[str] = []
        for idx in order:
            cand = library[int(idx)]
            if cand["episode_id"] == q["episode_id"]:
                continue
            picked_ids.append(str(cand["episode_id"]))
            picked_labels.append(str(cand["label"]))
            if len(picked_ids) >= top_k:
                break
        results.append(
            {
                "query_id": str(q["episode_id"]),
                "query_label": str(q["label"]),
                "retrieved_ids": picked_ids,
                "retrieved_labels": picked_labels,
            }
        )
    return results


def _retrieval_metrics(
    rows: Sequence[Mapping[str, Any]], library_counts: Mapping[str, int]
) -> dict[str, float]:
    p1 = p3 = r5 = mrr = 0.0
    n = len(rows) or 1
    for row in rows:
        qlab = row["query_label"]
        preds = row["retrieved_labels"]
        hits = [1 if lab == qlab else 0 for lab in preds]
        p1 += hits[0] if hits else 0.0
        p3 += sum(hits[:3]) / max(1, min(3, len(hits)))
        denom = min(5, max(1, library_counts.get(qlab, 1)))
        r5 += sum(hits[:5]) / denom
        rank = next((i + 1 for i, h in enumerate(hits) if h), 0)
        mrr += (1.0 / rank) if rank else 0.0
    return {
        "p_at_1": round(p1 / n, 4),
        "p_at_3": round(p3 / n, 4),
        "r_at_5": round(r5 / n, 4),
        "mrr": round(mrr / n, 4),
    }


def evaluate_corpus(corpus_dir: Path) -> dict[str, Any]:
    """Run full classical NLP evaluation (classification, retrieval, clustering) on Corpus v2."""
    features = of.extract_multimodal_features(corpus_dir)
    manifest = oc.evaluation_labels(corpus_dir)
    truth = {ep["episode_id"]: ep for ep in manifest["episodes"]}
    audit = leakage.audit_corpus_and_features(
        corpus_dir, features, preprocessing_fit_splits={"train"}
    )

    train_rows = [r for r in features if r["split"] == "train"]
    val_rows = [r for r in features if r["split"] == "val"]
    test_rows = [r for r in features if r["split"] == "test"]

    x_tr = [preprocess_log_text(r["logs_text"]) for r in train_rows]
    x_va = [preprocess_log_text(r["logs_text"]) for r in val_rows]
    x_te = [preprocess_log_text(r["logs_text"]) for r in test_rows]
    y_tr = [truth[r["episode_id"]]["fault_kind"] for r in train_rows]
    y_va = [truth[r["episode_id"]]["fault_kind"] for r in val_rows]
    y_te = [truth[r["episode_id"]]["fault_kind"] for r in test_rows]
    majority_label = Counter(y_tr).most_common(1)[0][0]

    models_out: dict[str, Any] = {}

    # 1. Majority baseline
    t0 = time.perf_counter()
    fit_ms = round((time.perf_counter() - t0) * 1000, 3)
    t1 = time.perf_counter()
    p_va = [majority_label] * len(y_va)
    p_te = [majority_label] * len(y_te)
    pred_ms = round((time.perf_counter() - t1) * 1000, 3)
    models_out["majority_baseline"] = {
        "val": _cls_metrics(y_va, p_va),
        "test": _cls_metrics(y_te, p_te),
        "cost": {"fit_ms": fit_ms, "predict_ms": pred_ms},
    }

    # 2. Keyword rule baseline
    t1 = time.perf_counter()
    p_va = _keyword_predict(x_va, majority_label)
    p_te = _keyword_predict(x_te, majority_label)
    pred_ms = round((time.perf_counter() - t1) * 1000, 3)
    models_out["keyword_rule_baseline"] = {
        "val": _cls_metrics(y_va, p_va),
        "test": _cls_metrics(y_te, p_te),
        "cost": {"fit_ms": 0.0, "predict_ms": pred_ms},
    }

    # 3. Template frequency baseline using train-fitted log_templates.Miner
    t0 = time.perf_counter()
    miner = lt.Miner(similarity=0.5).fit(x_tr)
    miner.freeze()
    tmpl_votes: dict[str, Counter[str]] = {}
    for text, lab in zip(x_tr, y_tr, strict=True):
        tm = miner.match(text) or "<UNKNOWN>"
        tmpl_votes.setdefault(tm, Counter())[lab] += 1
    tmpl_map = {k: v.most_common(1)[0][0] for k, v in tmpl_votes.items()}
    fit_ms = round((time.perf_counter() - t0) * 1000, 3)
    t1 = time.perf_counter()
    p_va = [tmpl_map.get(miner.match(tx) or "<UNKNOWN>", majority_label) for tx in x_va]
    p_te = [tmpl_map.get(miner.match(tx) or "<UNKNOWN>", majority_label) for tx in x_te]
    pred_ms = round((time.perf_counter() - t1) * 1000, 3)
    models_out["template_frequency_baseline"] = {
        "val": _cls_metrics(y_va, p_va),
        "test": _cls_metrics(y_te, p_te),
        "cost": {"fit_ms": fit_ms, "predict_ms": pred_ms, "templates": len(miner.templates())},
    }

    # 4-6. TF-IDF linear models (word 1-2 LogReg, word 1-2 LinearSVC, char_wb 3-5 LogReg)
    specs = (
        (
            "tfidf_word_logreg",
            "word",
            (1, 2),
            lambda: LogisticRegression(max_iter=1000, C=2.0, tol=1e-7),
        ),
        (
            "tfidf_word_linsvc",
            "word",
            (1, 2),
            lambda: LinearSVC(C=1.0, tol=1e-6, random_state=42),
        ),
        (
            "tfidf_char_logreg",
            "char_wb",
            (3, 5),
            lambda: LogisticRegression(max_iter=1000, C=2.0, tol=1e-7),
        ),
    )
    preds_by_model: dict[str, list[str]] = {}
    word_vec: TfidfVectorizer | None = None
    for name, analyzer, ngr, make_clf in specs:
        t0 = time.perf_counter()
        vec = fit_vectorizer(x_tr, analyzer=analyzer, ngram_range=ngr)
        if name == "tfidf_word_logreg":
            word_vec = vec
        X_tr = vec.transform(x_tr)
        clf = make_clf()
        clf.fit(X_tr, y_tr)
        fit_ms = round((time.perf_counter() - t0) * 1000, 3)
        t1 = time.perf_counter()
        p_va = _stable_predict(clf, vec.transform(x_va))
        p_te = _stable_predict(clf, vec.transform(x_te))
        pred_ms = round((time.perf_counter() - t1) * 1000, 3)
        preds_by_model[name] = p_te
        models_out[name] = {
            "val": _cls_metrics(y_va, p_va),
            "test": _cls_metrics(y_te, p_te),
            "cost": {"fit_ms": fit_ms, "predict_ms": pred_ms, "vocab_size": len(vec.vocabulary_)},
        }

    # Seen vs unseen template generalization on test
    seen_idx = [i for i, r in enumerate(test_rows) if not r["unseen_template"]]
    unseen_idx = [i for i, r in enumerate(test_rows) if r["unseen_template"]]
    template_gen = {
        "seen_templates": {
            "count": len(seen_idx),
            "tfidf_word_logreg": _cls_metrics(
                [y_te[i] for i in seen_idx],
                [preds_by_model["tfidf_word_logreg"][i] for i in seen_idx],
            ),
            "tfidf_char_logreg": _cls_metrics(
                [y_te[i] for i in seen_idx],
                [preds_by_model["tfidf_char_logreg"][i] for i in seen_idx],
            ),
        },
        "unseen_templates": {
            "count": len(unseen_idx),
            "tfidf_word_logreg": _cls_metrics(
                [y_te[i] for i in unseen_idx],
                [preds_by_model["tfidf_word_logreg"][i] for i in unseen_idx],
            ),
            "tfidf_char_logreg": _cls_metrics(
                [y_te[i] for i in unseen_idx],
                [preds_by_model["tfidf_char_logreg"][i] for i in unseen_idx],
            ),
        },
    }

    # Historical incident similarity retrieval (incident episodes only, querying train library)
    lib_docs = [
        {
            "episode_id": r["episode_id"],
            "text": r["logs_text"],
            "label": truth[r["episode_id"]]["fault_kind"],
            "domain": truth[r["episode_id"]]["fault_domain"],
        }
        for r in train_rows
        if truth[r["episode_id"]]["is_incident"]
    ]
    q_docs = [
        {
            "episode_id": r["episode_id"],
            "text": r["logs_text"],
            "label": truth[r["episode_id"]]["fault_kind"],
            "domain": truth[r["episode_id"]]["fault_domain"],
        }
        for r in test_rows
        if truth[r["episode_id"]]["is_incident"]
        and truth[r["episode_id"]]["fault_kind"] != "unknown_cause"
    ]
    ret_rows = retrieve_similar(lib_docs, q_docs, top_k=5)
    lib_counts = Counter(d["label"] for d in lib_docs)
    ret_overall = _retrieval_metrics(ret_rows, lib_counts)
    # Domain-level retrieval relevance
    dom_rows = [
        {
            "query_label": oc.FAULT_DOMAIN[r["query_label"]],
            "retrieved_labels": [oc.FAULT_DOMAIN[lab] for lab in r["retrieved_labels"]],
        }
        for r in ret_rows
    ]
    ret_domain = _retrieval_metrics(dom_rows, Counter(d["domain"] for d in lib_docs))

    # Unsupervised clustering on train incident TF-IDF (explicitly not verified semantic labels)
    assert word_vec is not None
    inc_tr_idx = [i for i, r in enumerate(train_rows) if truth[r["episode_id"]]["is_incident"]]
    X_clu = np.round(word_vec.transform([x_tr[i] for i in inc_tr_idx]).toarray(), 8)
    y_clu = [y_tr[i] for i in inc_tr_idx]
    k_clusters = min(len(set(y_clu)), max(2, len(inc_tr_idx) - 1))
    km = MiniBatchKMeans(n_clusters=k_clusters, random_state=42, n_init=5).fit(X_clu)
    agg = AgglomerativeClustering(n_clusters=k_clusters).fit(X_clu)

    def _clu_scores(labels_pred: Any) -> dict[str, float]:
        n_u = len(set(labels_pred))
        sil = float(silhouette_score(X_clu, labels_pred)) if 1 < n_u < len(X_clu) else 0.0
        return {
            "ari": round(float(adjusted_rand_score(y_clu, labels_pred)), 4),
            "nmi": round(float(normalized_mutual_info_score(y_clu, labels_pred)), 4),
            "homogeneity": round(float(homogeneity_score(y_clu, labels_pred)), 4),
            "completeness": round(float(completeness_score(y_clu, labels_pred)), 4),
            "silhouette": round(sil, 4),
        }

    return {
        "status": "exploratory_synthetic",
        "uses_llm_or_external_api": False,
        "corpus_version": manifest["generator_version"],
        "episodes": {"train": len(train_rows), "val": len(val_rows), "test": len(test_rows)},
        "split_audit_findings": audit,
        "classification": {
            "models": models_out,
            "template_generalization": template_gen,
            "note": (
                "Silent data-quality faults emit nominal INFO logs; text classifiers cannot "
                "separate them without data-quality signals."
            ),
        },
        "retrieval": {
            "query_excluded": True,
            "library_size": len(lib_docs),
            "query_size": len(q_docs),
            "overall": ret_overall,
            "by_domain": ret_domain,
        },
        "clustering": {
            "clusters_are_not_verified_labels": True,
            "n_clusters": k_clusters,
            "methods": {
                "minibatch_kmeans": _clu_scores(km.labels_),
                "agglomerative": _clu_scores(agg.labels_),
            },
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = evaluate_corpus(args.corpus)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
