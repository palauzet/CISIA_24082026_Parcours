from __future__ import annotations

import pandas as pd


def temporal_split(
    df: pd.DataFrame,
    ts_col: str = "timestamp",
    group_col: str = "machine",
    test_frac: float = 0.2,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split temporel PAR machine : les test_frac derniers points (dans le temps)
    de CHAQUE machine vont en test. Aucune fuite passe -> futur."""
    df = df.sort_values([group_col, ts_col])
    trains, tests = [], []
    for _, g in df.groupby(group_col, sort=False):
        k = int(round(len(g) * (1 - test_frac)))
        trains.append(g.iloc[:k])
        tests.append(g.iloc[k:])
    return pd.concat(trains), pd.concat(tests)
