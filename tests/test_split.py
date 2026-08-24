import pandas as pd
import pytest

from indusense.features.split import temporal_split


@pytest.mark.parametrize("machines", [["MACH-01"], ["MACH-01", "MACH-02", "MACH-03"]])
def test_no_time_leakage_per_machine(machines):
    rows = []
    for m in machines:
        for t in range(20):
            rows.append(
                {
                    "machine": m,
                    "timestamp": pd.Timestamp("2024-01-01") + pd.Timedelta(hours=t),
                    "temperature": float(t),
                }
            )
    tr, te = temporal_split(pd.DataFrame(rows), test_frac=0.25)
    for m in machines:
        assert tr[tr.machine == m].timestamp.max() <= te[te.machine == m].timestamp.min()
