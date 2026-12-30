import pandas as pd

DEFAULT_DATA = [
    {"Item": "Product 1", "Type": "Output", "Q1": 210.00, "P1": 7.20, "Q2": 247.25, "P2": 7.10},
    {"Item": "Product 2", "Type": "Output", "Q1": 200.00, "P1": 7.00, "Q2": 195.03, "P2": 7.15},
    {"Item": "Labour",    "Type": "Input",  "Q1": 100.00, "P1": 7.50, "Q2": 115.00, "P2": 7.70},
    {"Item": "Materials", "Type": "Input",  "Q1":  80.00, "P1": 8.60, "Q2":  79.20, "P2": 8.50},
    {"Item": "Energy",    "Type": "Input",  "Q1": 400.00, "P1": 1.50, "Q2": 428.00, "P2": 1.55},
    {"Item": "Capital",   "Type": "Input",  "Q1": 160.00, "P1": 3.80, "Q2": 164.80, "P2": 3.90},
]

PAPER_DIST_ANNUAL = [None, 0.985, 0.981, 0.989, 0.991, 0.978, 0.971, 0.980, 0.990, 0.997]
PAPER_PROD_ANNUAL = [None, 1.014, 1.009, 1.026, 1.024, 1.019, 1.003, 1.013, 1.017, 1.009]


def calculate_model(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["V1"] = df["Q1"] * df["P1"]
    df["Q1xP2"] = df["Q1"] * df["P2"]
    df["V2"] = df["Q2"] * df["P2"]

    outputs = df[df["Type"] == "Output"]
    inputs = df[df["Type"] == "Input"]

    c3, c4, c7 = outputs["V1"].sum(), outputs["Q1xP2"].sum(), outputs["V2"].sum()
    h3, h4, h7 = inputs["V1"].sum(), inputs["Q1xP2"].sum(), inputs["V2"].sum()

    f3, i4, f7 = c3 - h3, c4 - h4, c7 - h7
    j3 = c3 / h3 if h3 else float("nan")
    j4 = c4 / h4 if h4 else float("nan")
    j7 = c7 / h7 if h7 else float("nan")

    k = i4 - f3
    l = c4 / c3 if c3 else float("nan")
    m = h4 / h3 if h3 else float("nan")
    n = l / m if m else float("nan")

    p4 = c4 / h4 if h4 else float("nan")
    p7 = c7 / h7 if h7 else float("nan")
    q = p7 / p4 if p4 else float("nan")
    r = (q - 1) * c4
    s = c7 / c4 if c4 else float("nan")
    t = h7 / h4 if h4 else float("nan")
    u = (t - 1) * h4

    v = j7 / j3 if j3 else float("nan")
    x = c7 / c3 if c3 else float("nan")
    z = h7 / h3 if h3 else float("nan")

    return {
        "df": df,
        "c3": c3, "c4": c4, "c7": c7,
        "h3": h3, "h4": h4, "h7": h7,
        "f3": f3, "i4": i4, "f7": f7,
        "j3": j3, "j4": j4, "j7": j7,
        "k": k, "l": l, "m": m, "n": n,
        "p4": p4, "p7": p7, "q": q, "r": r,
        "s": s, "t": t, "u": u,
        "v": v, "x": x, "z": z,
        "fig4": {
            "output_volume": s,
            "returns": x,
            "output_distribution": l,
            "productivity": q,
            "profitability": v,
            "distribution": n,
            "input_volume": t,
            "costs": z,
            "input_distribution": m,
        },
    }


def calculate_time_series(model: dict, mode: str = "paper") -> pd.DataFrame:
    start_j3 = model["j3"]
    p2_dist, p2_prod = model["n"], model["q"]

    dist_annual = [None, p2_dist]
    prod_annual = [None, p2_prod]

    for i in range(2, 10):
        if mode == "paper":
            dist_annual.append(PAPER_DIST_ANNUAL[i])
            prod_annual.append(PAPER_PROD_ANNUAL[i])
        elif mode == "repeat":
            dist_annual.append(p2_dist)
            prod_annual.append(p2_prod)
        else:
            dist_annual.append(1.0)
            prod_annual.append(1.0)

    chain_dist, chain_prod, sv_rel = [start_j3], [start_j3], [start_j3]
    for i in range(1, 10):
        chain_dist.append(chain_dist[-1] * dist_annual[i])
        chain_prod.append(chain_prod[-1] * prod_annual[i])
        sv_rel.append(sv_rel[-1] * dist_annual[i] * prod_annual[i])

    return pd.DataFrame({
        "Period": list(range(1, 11)),
        "Chain index of distribution": chain_dist,
        "Annual index of distribution": [None] + dist_annual[1:],
        "Chain index of productivity": chain_prod,
        "Annual index of productivity": [None] + prod_annual[1:],
        "Surplus value of business (rel.)": sv_rel,
    })
