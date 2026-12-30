import pandas as pd
from engine import DEFAULT_DATA, calculate_model, calculate_time_series


def test_paper_numbers():
    m = calculate_model(pd.DataFrame(DEFAULT_DATA))

    assert round(m["c3"], 2) == 2912.00
    assert round(m["h3"], 2) == 2646.00
    assert round(m["f3"], 2) == 266.00
    assert round(m["j3"], 3) == 1.101

    assert round(m["c7"], 2) == 3149.94
    assert round(m["h7"], 2) == 2864.82
    assert round(m["f7"], 2) == 285.12
    assert round(m["j7"], 3) == 1.100

    assert round(m["l"], 3) == 1.003
    assert round(m["m"], 3) == 1.018
    assert round(m["n"], 3) == 0.985

    assert round(m["q"], 3) == 1.014
    assert round(m["s"], 3) == 1.078
    assert round(m["t"], 3) == 1.063
    assert round(m["v"], 3) == 0.999
    assert round(m["x"], 3) == 1.082
    assert round(m["z"], 3) == 1.083

    ts = calculate_time_series(m, mode="paper")
    assert round(ts.loc[1, "Chain index of productivity"], 3) == 1.116
    assert round(ts.loc[1, "Chain index of distribution"], 3) == 1.084
    assert round(ts.loc[1, "Surplus value of business (rel.)"], 3) == 1.100