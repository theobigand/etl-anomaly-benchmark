"""Shared paths and style tokens for the manuscript generators (Ledger direction)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
ROOT = PAPER.parent
BUILD = Path(os.environ.get("PAPER_BUILD", PAPER / "build"))
FIGS = PAPER / "figures"
EVID = ROOT / "verification" / "evidence"
V2 = EVID / "dataset_registry_v2"
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "src"), str(ROOT / "experiments")]

# Tokens of the Ledger design direction (paper, print)
INK = "#1b1b19"
MUTED = "#5b5a55"
ACCENT = "#8c2f24"
HAIR = "#cfccc0"
PAPER_BG = "#ffffff"

NAMES = {
    "zscore": "Z-score", "iqr": "IQR", "great_expectations": "Great Expectations",
    "isolation_forest": "Isolation Forest", "lof": "LOF", "ocsvm": "One-Class SVM",
    "ecod": "ECOD", "copod": "COPOD", "hbos": "HBOS", "knn": "KNN", "pca": "PCA",
    "autoencoder": "Autoencoder", "vae": "VAE", "deep_svdd": "Deep SVDD", "dif": "DIF",
    "ae1svm": "AE1SVM", "lunar": "LUNAR",
}
FAMILY = {k: ("rule" if i < 3 else "classical" if i < 11 else "neural")
          for i, k in enumerate(NAMES)}
