# DR-0007: operational model registry, MLflow and the incident console

Date: 2026-12-23. Status: accepted, approved by the owner.

## Decision

1. The deployed run-incident model is a JSON document in a file registry with champion, previous and history. MLflow
   holds derived copies for exploration only, for scientific records and for promotions, in separate experiments.
2. The console is a Grafana dashboard over Loki records. No new application.

## Why

* A pickle or a registry service would add a trust boundary and a runtime dependency to a model of 16 coefficients.
* Sealed records are the scientific authority; a second authoritative store would let the two disagree.
* Grafana already reads logs, traces and metrics; the Explorer is a private reading site, not an operational view.

## Not chosen

MLflow model registry (nothing would deploy from it), a web console, a drift library (the stability index is a few
lines), language models or embeddings for diagnosis (no requirement that the compared methods leave unmet).
