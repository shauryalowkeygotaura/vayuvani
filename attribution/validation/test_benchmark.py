import numpy as np
import pandas as pd

from . import benchmark as B


def test_ratio_sign_comes_from_training_rows():
    train = pd.DataFrame({"r": [1.0, 2.0, 3.0, 4.0], "y": [1, 1, 0, 0]})  # high ratio = not elevated
    test = pd.DataFrame({"r": [0.5, 5.0]})
    score, hard = B.ratio_scores(train, test, "r")
    assert score[0] > score[1]
    assert hard.tolist() == [1, 0]


def test_metrics_perfect_and_selective():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.01, 0.4, 0.6, 0.99])
    m = B.metrics(y, p, (p >= 0.5).astype(int), p)
    assert m["auc"] == 1.0 and m["balacc"] == 1.0
    assert m["sel_precision"] == 1.0 and m["sel_coverage"] == 0.5


def test_report_renders_missing_selective_as_na():
    res = pd.DataFrame([{"source": "traffic", "key": "k", "method": "Ratio rule (x)", "n": 4, "up": 2,
                         "auc": 0.5, "balacc": 0.5}])
    t = B.report(res)
    assert "| k | Ratio rule (x) | 4 (2) | 0.50 | 50.0% | n/a | n/a |" in t
