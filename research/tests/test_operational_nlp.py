"""Tests for classical local operational NLP (#172): classification, retrieval, clustering."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import operational_corpus as oc  # noqa: E402
import operational_nlp as nlp  # noqa: E402


def test_preprocess_folds_multiline_stack_traces_and_masks_dynamic_tokens():
    raw = (
        "2026-11-29T10:15:32Z ERROR Worker 550e8400-e29b-41d4-a716-446655440000 failed\n"
        "  File /var/data/run_9941/stage.py line 412\n"
        "TimeoutError: socket 0xdeadbeef1234 timed out after 30.5s"
    )
    cleaned = nlp.preprocess_log_text(raw)
    assert cleaned == (
        "<TS> ERROR Worker <UUID> failed "
        "File <PATH> line <NUM> "
        "TimeoutError: socket <HEX> timed out after <NUM>"
    )
    assert nlp.preprocess_log_text("") == "<EMPTY_LOG>"
    assert nlp.preprocess_log_text("   \n  ") == "<EMPTY_LOG>"


def test_keyword_rules_vectorizer_and_retrieval_helper_boundaries():
    for expected_label, keywords in nlp._KEYWORD_RULES:
        assert nlp._keyword_predict([f"ERR {keywords[0]} detected"], "normal") == [expected_label]
    assert nlp._keyword_predict(["completely neutral nominal line"], "normal") == ["normal"]

    assert nlp._cls_metrics(["a", "b"], ["a", "a"]) == {
        "macro_f1": 0.3333,
        "weighted_f1": 0.3333,
        "accuracy": 0.5,
    }

    vec_w = nlp.fit_vectorizer(["alpha <NUM> beta", "alpha gamma"])
    assert vec_w.analyzer == "word" and vec_w.ngram_range == (1, 2)
    assert vec_w.lowercase is True and vec_w.sublinear_tf is True and vec_w.max_features == 3000
    assert vec_w.token_pattern == r"(?u)<[A-Z_]+>|\b\w+\b"
    vec_c = nlp.fit_vectorizer(
        ["alpha beta", "gamma delta"], analyzer="char_wb", ngram_range=(3, 5)
    )
    assert vec_c.analyzer == "char_wb" and vec_c.ngram_range == (3, 5)

    assert nlp._retrieval_metrics([], {}) == {
        "p_at_1": 0.0,
        "p_at_3": 0.0,
        "r_at_5": 0.0,
        "mrr": 0.0,
    }
    rm = nlp._retrieval_metrics(
        [
            {"query_label": "a", "retrieved_labels": ["b", "a", "c", "a", "d"]},
            {"query_label": "z", "retrieved_labels": ["b", "c"]},
            {"query_label": "a", "retrieved_labels": []},
        ],
        {"a": 2},
    )
    assert rm == {"p_at_1": 0.0, "p_at_3": 0.1111, "r_at_5": 0.3333, "mrr": 0.1667}


def test_evaluate_operational_nlp_runs_all_tasks_without_leakage(tmp_path, monkeypatch):
    corp = tmp_path / "corp"
    oc.generate(seed=2026, out=corp, scale=1)
    ticks = iter(100.0 + 0.001234 * i for i in range(1, 200))
    monkeypatch.setattr(nlp.time, "perf_counter", lambda: next(ticks))
    report = nlp.evaluate_corpus(corp)

    assert report["status"] == "exploratory_synthetic"
    assert report["uses_llm_or_external_api"] is False
    assert report["corpus_version"] == "2.0.0"
    assert report["episodes"] == {"train": 143, "val": 37, "test": 60}
    assert report["split_audit_findings"] == []

    cls = report["classification"]
    assert cls["note"].startswith("Silent data-quality faults emit nominal INFO logs")
    expected_test = {
        "majority_baseline": {"macro_f1": 0.0141, "weighted_f1": 0.0568, "accuracy": 0.1833},
        "keyword_rule_baseline": {"macro_f1": 0.4564, "weighted_f1": 0.4652, "accuracy": 0.5667},
        "template_frequency_baseline": {
            "macro_f1": 0.4462,
            "weighted_f1": 0.4247,
            "accuracy": 0.45,
        },
        "tfidf_word_logreg": {"macro_f1": 0.4893, "weighted_f1": 0.4735, "accuracy": 0.5167},
        "tfidf_word_linsvc": {"macro_f1": 0.4506, "weighted_f1": 0.4425, "accuracy": 0.4833},
        "tfidf_char_logreg": {"macro_f1": 0.4819, "weighted_f1": 0.4736, "accuracy": 0.5333},
    }
    expected_val = {
        "keyword_rule_baseline": {"accuracy": 0.4324, "macro_f1": 0.3364, "weighted_f1": 0.4162},
        "majority_baseline": {"accuracy": 0.2973, "macro_f1": 0.0208, "weighted_f1": 0.1363},
        "template_frequency_baseline": {
            "accuracy": 0.7297,
            "macro_f1": 0.5767,
            "weighted_f1": 0.6368,
        },
        "tfidf_char_logreg": {"accuracy": 0.7297, "macro_f1": 0.5561, "weighted_f1": 0.6369},
        "tfidf_word_linsvc": {"accuracy": 0.7297, "macro_f1": 0.5561, "weighted_f1": 0.6369},
        "tfidf_word_logreg": {"accuracy": 0.7297, "macro_f1": 0.5767, "weighted_f1": 0.6368},
    }
    iterative = {"tfidf_word_logreg", "tfidf_word_linsvc", "tfidf_char_logreg"}
    for model_name, expected in expected_test.items():
        m = cls["models"][model_name]
        if model_name in iterative:
            assert m["test"] == pytest.approx(expected, abs=0.012), model_name
            assert m["val"] == pytest.approx(expected_val[model_name], abs=0.012), model_name
        else:
            assert m["test"] == expected, model_name
            assert m["val"] == expected_val[model_name], model_name
        expected_fit = 0.0 if model_name == "keyword_rule_baseline" else 1.234
        assert m["cost"]["fit_ms"] == expected_fit, model_name
        assert m["cost"]["predict_ms"] == 1.234, model_name
    assert cls["models"]["template_frequency_baseline"]["cost"]["templates"] == 33
    assert cls["models"]["tfidf_word_logreg"]["cost"]["vocab_size"] == 878
    assert cls["models"]["tfidf_word_linsvc"]["cost"]["vocab_size"] == 878
    assert cls["models"]["tfidf_char_logreg"]["cost"]["vocab_size"] == 3000

    # Seen vs unseen template breakdown
    tg = cls["template_generalization"]
    assert tg["seen_templates"]["count"] == 28
    assert tg["unseen_templates"]["count"] == 32
    assert tg["seen_templates"]["tfidf_word_logreg"] == pytest.approx(
        {"accuracy": 0.7857, "macro_f1": 0.6984, "weighted_f1": 0.7143}, abs=0.012
    )
    assert tg["seen_templates"]["tfidf_char_logreg"] == pytest.approx(
        {"accuracy": 0.7857, "macro_f1": 0.6984, "weighted_f1": 0.7143}, abs=0.012
    )
    assert tg["unseen_templates"]["tfidf_word_logreg"] == pytest.approx(
        {"accuracy": 0.2812, "macro_f1": 0.1501, "weighted_f1": 0.1723}, abs=0.012
    )
    assert tg["unseen_templates"]["tfidf_char_logreg"] == pytest.approx(
        {"accuracy": 0.3125, "macro_f1": 0.1823, "weighted_f1": 0.1997}, abs=0.012
    )

    # Retrieval excludes query incident and reports exact P@1, P@3, R@5, MRR
    ret = report["retrieval"]
    assert ret["query_excluded"] is True
    assert ret["library_size"] == 95 and ret["query_size"] == 38
    assert ret["overall"] == {"p_at_1": 0.5, "p_at_3": 0.4561, "r_at_5": 0.3053, "mrr": 0.5754}
    assert ret["by_domain"] == {"p_at_1": 0.7105, "p_at_3": 0.7105, "r_at_5": 0.6, "mrr": 0.7816}

    # Unsupervised clustering explicitly disclaims verified semantic labels
    clu = report["clustering"]
    assert clu["clusters_are_not_verified_labels"] is True
    assert clu["n_clusters"] == 19
    assert clu["methods"]["minibatch_kmeans"] == pytest.approx(
        {
            "ari": 0.2314,
            "nmi": 0.6922,
            "homogeneity": 0.6683,
            "completeness": 0.7178,
            "silhouette": 0.4737,
        },
        abs=0.012,
    )
    assert clu["methods"]["agglomerative"] == pytest.approx(
        {
            "ari": 0.2606,
            "nmi": 0.7086,
            "homogeneity": 0.6875,
            "completeness": 0.7311,
            "silhouette": 0.4846,
        },
        abs=0.012,
    )


def test_retrieval_strictly_excludes_query_episode():
    docs = [
        {"episode_id": "ep1", "text": "connection refused postgres port", "label": "dependency"},
        {"episode_id": "ep2", "text": "connection refused upstream host", "label": "dependency"},
        {"episode_id": "ep3", "text": "column missing integer cast failed", "label": "schema"},
    ]
    res = nlp.retrieve_similar(docs, docs, top_k=2)
    assert len(res) == 3
    for row in res:
        assert row["query_id"] not in row["retrieved_ids"]
        assert len(row["retrieved_ids"]) == 2
        assert len(row["retrieved_labels"]) == 2
    assert res[0]["query_id"] == "ep1" and res[0]["query_label"] == "dependency"
    assert res[0]["retrieved_ids"][0] == "ep2" and res[0]["retrieved_labels"][0] == "dependency"
    res1 = nlp.retrieve_similar(docs, [docs[0]], top_k=1)
    assert res1[0]["retrieved_ids"] == ["ep2"]


def test_retrieval_breaks_cosine_ties_stably_at_8_decimals(monkeypatch):
    import numpy as np

    lib = [
        {"episode_id": "a", "text": "alpha", "label": "l1"},
        {"episode_id": "b", "text": "beta", "label": "l2"},
        {"episode_id": "c", "text": "gamma", "label": "l3"},
    ]
    q = [{"episode_id": "q", "text": "alpha", "label": "l1"}]
    # Differences below 1e-8 tie and preserve library index order (a before b); 1e-7 wins
    monkeypatch.setattr(
        nlp, "cosine_similarity", lambda *_args: np.array([[0.500000001, 0.500000004, 0.5000001]])
    )
    res = nlp.retrieve_similar(lib, q, top_k=3)
    assert res[0]["retrieved_ids"] == ["c", "a", "b"]


def test_stable_predict_breaks_decision_function_ties_at_6_decimals():
    import numpy as np

    class _DummyClf:
        classes_ = np.array(["alpha", "beta", "gamma"])

        def decision_function(self, mat):
            return np.asarray(mat, dtype=float)

    preds = nlp._stable_predict(
        _DummyClf(),
        [
            [0.50000001, 0.50000004, 0.1],  # tie at 6 decimals -> first class "alpha"
            [0.500000, 0.500010, 0.1],  # distinct at 5th decimal -> "beta"
            [0.1, 0.2, 0.9],  # clear winner -> "gamma"
        ],
    )
    assert preds == ["alpha", "beta", "gamma"]


def test_train_only_vectorizer_vocabulary_ignores_test_tokens():
    train_texts = ["alpha beta gamma", "alpha delta"]
    test_texts = ["alpha zzzunseentoken999"]
    vec = nlp.fit_vectorizer(train_texts, analyzer="word", ngram_range=(1, 2))
    assert "zzzunseentoken999" not in vec.vocabulary_
    mat = vec.transform(test_texts)
    assert mat.shape[0] == 1


def test_main_cli_writes_json_report(tmp_path):
    import json

    corp = tmp_path / "corp"
    out = tmp_path / "sub" / "nlp_eval.json"
    oc.generate(seed=7, out=corp, scale=1)
    rc = nlp.main(["--corpus", str(corp), "--out", str(out)])
    assert rc == 0
    txt = out.read_text()
    parsed = json.loads(txt)
    assert txt == json.dumps(parsed, indent=2, sort_keys=True) + "\n"
    assert parsed["status"] == "exploratory_synthetic" and parsed["corpus_version"] == "2.0.0"
    with pytest.raises(ValueError):
        nlp.fit_vectorizer([], analyzer="word", ngram_range=(1, 1))
