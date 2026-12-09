import numpy as np
import pandas as pd

from app.ml.features import FEATURES, features_at, product_stats


def _data(n=3, weeks=70, seed=0):
    rng = np.random.default_rng(seed)
    return rng.poisson(20, size=(n, weeks)).astype(float)


def test_features_for_week_t_ignore_the_future():
    U = _data()
    t = 60
    wk = pd.Timestamp("2011-03-07")
    stats = product_stats(U, t)
    first = np.zeros(3)
    a = features_at(U, t, wk, stats, first)
    U2 = U.copy()
    U2[:, t:] = 9999.0  # change week t and everything after it
    b = features_at(U2, t, wk, stats, first)
    pd.testing.assert_frame_equal(a, b)


def test_columns_and_lags():
    U = _data()
    f = features_at(U, 60, pd.Timestamp("2011-03-07"), product_stats(U, 60), np.zeros(3))
    assert list(f.columns) == FEATURES
    assert np.allclose(f["lag_1"], U[:, 59]) and np.allclose(f["lag_4"], U[:, 56]) and np.allclose(f["lag_52"], U[:, 8])


def test_lag_52_is_missing_early_on():
    U = _data()
    f = features_at(U, 20, pd.Timestamp("2010-04-26"), product_stats(U, 20), np.zeros(3))
    assert f["lag_52"].isna().all()


def test_product_stats_use_only_training_window():
    U = _data()
    s1 = product_stats(U, 40)
    U2 = U.copy()
    U2[:, 40:] = 1e6
    assert np.allclose(s1["mean"], product_stats(U2, 40)["mean"])
