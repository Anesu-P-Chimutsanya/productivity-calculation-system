import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import json
import textwrap
from engine import calculate_model, calculate_time_series

st.set_page_config(page_title="Saari Productivity Model", layout="wide")
st.title("Productivity & Surplus Value Measurement System")
st.caption("Based on Seppo Saari (2006) — Enter your figures in Table 1, then click 'Save & Calculate All Stages'.")

def blank_df():
    return pd.DataFrame([{"Item": "", "Q1": 0.0, "P1": 0.0, "Q2": 0.0, "P2": 0.0}])

def render_html(content: str):
    """Render raw HTML safely without Markdown turning indented HTML into a code block."""
    content = textwrap.dedent(content).strip()
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)

if "out_df" not in st.session_state:
    st.session_state.out_df = blank_df()
if "in_df" not in st.session_state:
    st.session_state.in_df = blank_df()
if "ver" not in st.session_state:
    st.session_state.ver = 0
if "calculated" not in st.session_state:
    st.session_state.calculated = False

# ---------- SIDEBAR ----------
st.sidebar.header("Projection for Periods 3–10")
mode = st.sidebar.selectbox(
    "How should periods 3–10 behave?",
    ["paper", "repeat", "flat"],
    format_func=lambda x: {
        "paper": "Paper default rates (Table 3)",
        "repeat": "Repeat my Period 2 rates",
        "flat": "Flat (1.000)",
    }[x],
)

st.sidebar.markdown("---")
st.sidebar.header("Calculator Actions")

if st.sidebar.button("🧹 Clear All (New Problem)"):
    st.session_state.out_df = blank_df()
    st.session_state.in_df = blank_df()
    st.session_state.ver += 1
    st.session_state.calculated = False
    st.rerun()

if st.sidebar.button("↩️ Reset to Example Values"):
    st.session_state.out_df = pd.DataFrame([
        {"Item": "product 1", "Q1": 105.0, "P1": 7.0, "Q2": 120.0, "P2": 7.0},
        {"Item": "product 2", "Q1": 100.0, "P1": 5.0, "Q2": 110.0, "P2": 6.0},
        {"Item": "product 3", "Q1": 200.0, "P1": 4.0, "Q2": 190.0, "P2": 5.0},
        {"Item": "Product 4", "Q1": 70.0,  "P1": 6.0, "Q2": 96.0,  "P2": 7.0},
    ])
    st.session_state.in_df = pd.DataFrame([
        {"Item": "labour",    "Q1": 300.0, "P1": 8.0, "Q2": 310.0, "P2": 9.0},
        {"Item": "materials", "Q1": 240.0, "P1": 9.0, "Q2": 250.0, "P2": 8.0},
        {"Item": "energy",    "Q1": 200.0, "P1": 6.0, "Q2": 280.0, "P2": 5.0},
        {"Item": "capital",   "Q1": 150.0, "P1": 5.0, "Q2": 160.0, "P2": 6.0},
        {"Item": "Other 1",   "Q1": 0.0,   "P1": 0.0, "Q2": 0.0,   "P2": 0.0},
    ])
    st.session_state.ver += 1
    st.session_state.calculated = True
    st.rerun()

uploaded = st.sidebar.file_uploader("Load saved JSON", type=["json"])
if uploaded is not None:
    try:
        loaded = json.load(uploaded)
        st.session_state.out_df = pd.DataFrame(loaded["outputs"])
        st.session_state.in_df = pd.DataFrame(loaded["inputs"])
        st.session_state.ver += 1
        st.session_state.calculated = True
        st.sidebar.success("Project loaded.")
        st.rerun()
    except Exception as e:
        st.sidebar.error(f"Could not load: {e}")

# ---------- TABLE 1 EDITABLE ----------
st.subheader("1. TABLE 1 — Enter Your Figures")

st.markdown("### OUTPUT (Products)")
out_edited = st.data_editor(
    st.session_state.out_df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Item": st.column_config.TextColumn("Product Name"),
        "Q1": st.column_config.NumberColumn("QTY (p1)", format="%.2f"),
        "P1": st.column_config.NumberColumn("PRICE (p1)", format="%.2f"),
        "Q2": st.column_config.NumberColumn("QTY (p2)", format="%.2f"),
        "P2": st.column_config.NumberColumn("PRICE (p2)", format="%.2f"),
    },
    key=f"out_editor_{st.session_state.ver}",
)

st.markdown("### INPUTS")
in_edited = st.data_editor(
    st.session_state.in_df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Item": st.column_config.TextColumn("Input Name"),
        "Q1": st.column_config.NumberColumn("QTY (p1)", format="%.2f"),
        "P1": st.column_config.NumberColumn("PRICE (p1)", format="%.2f"),
        "Q2": st.column_config.NumberColumn("QTY (p2)", format="%.2f"),
        "P2": st.column_config.NumberColumn("PRICE (p2)", format="%.2f"),
    },
    key=f"in_editor_{st.session_state.ver}",
)

# ---------- ALWAYS-VISIBLE SAVE & CALCULATE BUTTON ----------
st.markdown("---")
save_col, info_col = st.columns([1, 2])
with save_col:
    if st.button("✅ Save & Calculate All Stages", type="primary", use_container_width=True):
        st.session_state.out_df = out_edited.copy()
        st.session_state.in_df = in_edited.copy()
        st.session_state.ver += 1
        st.session_state.calculated = True
        st.rerun()
with info_col:
    if st.session_state.calculated:
        st.success("Figures saved and all stages calculated below.")
    else:
        st.info("Enter your figures above, then click ✅ Save & Calculate All Stages.")

if not st.session_state.calculated:
    st.stop()

out_df = st.session_state.out_df.copy()
in_df = st.session_state.in_df.copy()

def clean_for_calc(df):
    df = df.copy()
    for col in ["Q1", "P1", "Q2", "P2"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["Item"] = df["Item"].fillna("").astype(str).str.strip()
    mask = (df["Item"] != "") | (df[["Q1", "P1", "Q2", "P2"]].abs().sum(axis=1) > 0)
    return df[mask].reset_index(drop=True)

out_clean = clean_for_calc(out_df)
in_clean = clean_for_calc(in_df)

if len(out_clean) == 0 or len(in_clean) == 0:
    st.warning("Please enter at least one Product and one Input, then click Save & Calculate.")
    st.stop()

combined_df = pd.concat([
    out_clean.assign(Type="Output"),
    in_clean.assign(Type="Input"),
], ignore_index=True)[["Item", "Type", "Q1", "P1", "Q2", "P2"]]

m = calculate_model(combined_df)

# Guard if totals are zero
if pd.isna(m["j3"]) or m["h3"] == 0 or m["c3"] == 0:
    st.warning("⚠️ Total Output (c3) or Total Inputs (h3) is zero. Enter valid values and click Save & Calculate.")
    st.stop()

# ---------- TABLE 1 CALCULATED WITH DEFLATOR ----------
st.subheader("1b. TABLE 1 CALCULATED — Period 1 | Deflator (Q1×P2) | Period 2")

def html_t1_table():
    # ---- CHANGE THESE COLOURS IF YOU WANT ----
    C_TEXT      = "#111827"   # normal text
    C_ROW_BG    = "#ffffff"   # normal row background (fixes black rows)
    C_HEAD_BG   = "#e2e8f0"   # main header background
    C_HEAD2_BG  = "#f1f5f9"   # sub-header background
    C_DEFL_BG   = "#fef9c3"   # Deflator (Q1×P2) background
    C_P2VAL_BG  = "#fef08a"   # Period 2 VALUE background
    C_TOTAL_BG  = "#fef9c3"   # Total Output / Total Inputs background
    C_SURP_BG   = "#dbeafe"   # surplus rows background
    C_SURP_TEXT = "#1e3a8a"   # surplus rows text
    C_BORDER    = "#cbd5e1"   # cell borders
    # ------------------------------------------

    td_base = f"padding:6px 8px; border:1px solid {C_BORDER}; background:{C_ROW_BG}; color:{C_TEXT};"
    td_left = f"text-align:left; font-weight:600; {td_base}"
    td_num  = f"text-align:right; {td_base}"
    td_defl = f"text-align:right; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_DEFL_BG}; color:#713f12; font-weight:700;"
    td_p2v  = f"text-align:right; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_P2VAL_BG}; color:#713f12; font-weight:800;"

    rows_html = []

    # Output rows
    for _, r in out_clean.iterrows():
        rows_html.append(f"""
        <tr style="background:{C_ROW_BG}; color:{C_TEXT};">
            <td style="{td_left}">{r['Item']}</td>
            <td style="{td_num}">{r['Q1']:,.2f}</td>
            <td style="{td_num}">{r['P1']:,.2f}</td>
            <td style="{td_num}">{r['Q1']*r['P1']:,.2f}</td>
            <td style="{td_defl}">{r['Q1']*r['P2']:,.2f}</td>
            <td style="{td_num}">{r['Q2']:,.2f}</td>
            <td style="{td_num}">{r['P2']:,.2f}</td>
            <td style="{td_p2v}">{r['Q2']*r['P2']:,.2f}</td>
        </tr>""")

    # Total Output
    rows_html.append(f"""
    <tr style="background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">
        <td style="text-align:left; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">Total Output (c)</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{out_clean['Q1'].sum():,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{m['c3']:,.2f}</td>
        <td style="{td_defl}">{m['c4']:,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{out_clean['Q2'].sum():,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT};">—</td>
        <td style="{td_p2v}">{m['c7']:,.2f}</td>
    </tr>""")

    # Input rows
    for _, r in in_clean.iterrows():
        rows_html.append(f"""
        <tr style="background:{C_ROW_BG}; color:{C_TEXT};">
            <td style="{td_left}">{r['Item']}</td>
            <td style="{td_num}">{r['Q1']:,.2f}</td>
            <td style="{td_num}">{r['P1']:,.2f}</td>
            <td style="{td_num}">{r['Q1']*r['P1']:,.2f}</td>
            <td style="{td_defl}">{r['Q1']*r['P2']:,.2f}</td>
            <td style="{td_num}">{r['Q2']:,.2f}</td>
            <td style="{td_num}">{r['P2']:,.2f}</td>
            <td style="{td_p2v}">{r['Q2']*r['P2']:,.2f}</td>
        </tr>""")

    # Total Inputs + Surplus
    rows_html.append(f"""
    <tr style="background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">
        <td style="text-align:left; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">Total Inputs (h)</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{in_clean['Q1'].sum():,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{m['h3']:,.2f}</td>
        <td style="{td_defl}">{m['h4']:,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT}; font-weight:700;">{in_clean['Q2'].sum():,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_TOTAL_BG}; color:{C_TEXT};">—</td>
        <td style="{td_p2v}">{m['h7']:,.2f}</td>
    </tr>
    <tr style="background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">
        <td style="text-align:left; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">i: surplus value (abs)</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">{m['f3']:,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_DEFL_BG}; color:#713f12; font-weight:700;">{m['i4']:,.2f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="{td_p2v}">{m['f7']:,.2f}</td>
    </tr>
    <tr style="background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">
        <td style="text-align:left; padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">j: surplus value (rel)</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT}; font-weight:700;">{m['j3']:.4f}</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="padding:6px 8px; border:1px solid {C_BORDER}; background:{C_SURP_BG}; color:{C_SURP_TEXT};">—</td>
        <td style="{td_p2v}">{m['j7']:.4f}</td>
    </tr>""")

    rows_joined = "\n".join(rows_html)

    return f"""
    <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:right; background:{C_ROW_BG}; color:{C_TEXT};">
      <thead>
        <tr style="background:{C_HEAD_BG}; color:{C_TEXT}; font-weight:800;">
          <th rowspan="2" style="text-align:left; padding:8px; border:1px solid {C_BORDER}; background:{C_HEAD_BG}; color:{C_TEXT};">Item</th>
          <th colspan="3" style="text-align:center; padding:8px; border:1px solid {C_BORDER}; background:{C_HEAD_BG}; color:{C_TEXT};">PERIOD 1</th>
          <th colspan="1" style="text-align:center; padding:8px; border:1px solid {C_BORDER}; background:{C_DEFL_BG}; color:#713f12;">DEFLATOR</th>
          <th colspan="3" style="text-align:center; padding:8px; border:1px solid {C_BORDER}; background:{C_HEAD_BG}; color:{C_TEXT};">PERIOD 2</th>
        </tr>
        <tr style="background:{C_HEAD2_BG}; color:{C_TEXT}; font-weight:700;">
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">QTY(p1)</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">PRICE(p1)</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">VALUE</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_DEFL_BG}; color:#713f12;">Q1×P2</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">QTY(p2)</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">PRICE(p2)</th>
          <th style="padding:6px; border:1px solid {C_BORDER}; background:{C_HEAD2_BG}; color:{C_TEXT};">VALUE</th>
        </tr>
      </thead>
      <tbody style="background:{C_ROW_BG}; color:{C_TEXT};">
        {rows_joined}
      </tbody>
    </table>
    </div>
    """

render_html(html_t1_table())

# ---------- TABLE 2 ----------
st.subheader("2. TABLE 2 — Production Model (Formulas k to z)")

t2_data = [
    ("k: change of distribution (abs): i4 − i3", m["k"], False, False),
    ("l: Distribution index of output: c4 / c3", m["l"], False, True),
    ("m: Distribution index of input: h4 / h3", m["m"], True, True),
    ("n: Distribution index (l / m)", m["n"], False, True),
    (f"p: productivity: c4/h4 = {m['p4']:.4f} → c7/h7 = {m['p7']:.4f}", m["p7"], False, False),
    ("q: productivity index: p7 / p4", m["q"], False, True),
    ("r: change of productivity (abs): (q − 1) × c4", m["r"], False, False),
    ("s: vol.index of output: c7 / c4", m["s"], False, True),
    ("t: vol.index of input: h7 / h4", m["t"], True, True),
    ("u: change of input vol (abs): (t − 1) × h4", m["u"], True, False),
    ("v: change in profitability: j7 / j3", m["v"], False, True),
    ("x: change of returns: c7 / c3", m["x"], False, True),
    ("z: change of costs: h7 / h3", m["z"], True, True),
]

t2_df = pd.DataFrame(
    [(label, val) for label, val, _, _ in t2_data],
    columns=["Metric", "Value"]
)

invert_flags = [inv for _, _, inv, _ in t2_data]
colour_flags = [cf for _, _, _, cf in t2_data]

def style_value_col(series):
    styles = []
    for i, val in enumerate(series):
        if not colour_flags[i]:
            styles.append("font-weight:700;")
            continue
        inv = invert_flags[i]
        if inv:
            if val > 1.002:
                styles.append("background-color:#fecaca; color:#7f1d1d; font-weight:700;")
            elif val < 0.998:
                styles.append("background-color:#bbf7d0; color:#14532d; font-weight:700;")
            else:
                styles.append("background-color:#fef08a; color:#713f12; font-weight:700;")
        else:
            if val > 1.002:
                styles.append("background-color:#bbf7d0; color:#14532d; font-weight:700;")
            elif val < 0.998:
                styles.append("background-color:#fecaca; color:#7f1d1d; font-weight:700;")
            else:
                styles.append("background-color:#fef08a; color:#713f12; font-weight:700;")
    return styles

st.dataframe(
    t2_df.style
    .apply(style_value_col, subset=["Value"])
    .format({"Value": "{:,.3f}"}),
    use_container_width=True, hide_index=True,
)

# ---------- FIGURE 4 ----------
st.subheader("3. Figure 4 — Variables of Business Performance (Colour Alerts)")

def alert_box(val, invert=False):
    if invert:
        if val > 1.002: return "#fecaca", "#7f1d1d", "#dc2626", f"▲ PRESSURE +{(val-1)*100:.1f}%"
        elif val < 0.998: return "#bbf7d0", "#14532d", "#16a34a", f"▼ SAVING {(val-1)*100:.1f}%"
        else: return "#fef08a", "#713f12", "#ca8a04", "● NEUTRAL"
    else:
        if val > 1.002: return "#bbf7d0", "#14532d", "#16a34a", f"▲ GOOD +{(val-1)*100:.1f}%"
        elif val < 0.998: return "#fecaca", "#7f1d1d", "#dc2626", f"▼ ALERT {(val-1)*100:.1f}%"
        else: return "#fef08a", "#713f12", "#ca8a04", "● NEUTRAL"

f4 = m["fig4"]

def render_box(title, val, inv):
    bg, fg, bd, badge = alert_box(val, invert=inv)
    return (
        f'<div style="border:2px solid {bd}; background:{bg}; color:{fg}; '
        f'padding:12px; text-align:center; border-radius:8px; min-height:95px;">'
        f'<div style="font-size:0.78rem; font-weight:700; color:{fg};">{title}</div>'
        f'<div style="font-size:1.45rem; font-weight:900; color:{fg}; margin-top:2px;">{val:.3f}</div>'
        f'<div style="font-size:0.7rem; font-weight:800; margin-top:4px; color:{fg};">{badge}</div>'
        f'</div>'
    )

fig4_html = f"""
<div style="display:grid; grid-template-columns:130px 1fr 1fr 1fr; gap:10px; align-items:center; margin-top:8px;">
  <div></div>
  <div style="font-weight:700; text-align:center; color:#475569;">Real process</div>
  <div style="font-weight:700; text-align:center; color:#475569;">Business process</div>
  <div style="font-weight:700; text-align:center; color:#475569;">Distribution process</div>

  <div style="font-weight:700; font-size:0.8rem; color:#475569;">Output process</div>
  {render_box("Change of output volume", f4["output_volume"], False)}
  {render_box("Change of returns", f4["returns"], False)}
  {render_box("Change of output distribution", f4["output_distribution"], False)}

  <div style="font-weight:700; font-size:0.8rem; color:#475569;">Profitability process</div>
  {render_box("Change of productivity", f4["productivity"], False)}
  {render_box("Change of profitability", f4["profitability"], False)}
  {render_box("Change of distribution", f4["distribution"], False)}

  <div style="font-weight:700; font-size:0.8rem; color:#475569;">Input process</div>
  {render_box("Change of input volume", f4["input_volume"], True)}
  {render_box("Change of costs", f4["costs"], True)}
  {render_box("Change of input distribution", f4["input_distribution"], True)}
</div>
<div style="margin-top:10px; font-size:0.8rem; color:#64748b;">
  Legend: <span style="background:#bbf7d0; color:#14532d; padding:2px 6px; border-radius:4px; font-weight:700;">Green = Good</span>
  &nbsp;<span style="background:#fef08a; color:#713f12; padding:2px 6px; border-radius:4px; font-weight:700;">Yellow = Neutral</span>
  &nbsp;<span style="background:#fecaca; color:#7f1d1d; padding:2px 6px; border-radius:4px; font-weight:700;">Red = Alert / Pressure</span>
</div>
"""
render_html(fig4_html)
st.caption(f"Identity check: {m['q']:.3f} × {m['n']:.3f} = {m['q']*m['n']:.3f} (profitability = {m['v']:.3f})")

# ---------- PARTIAL PRODUCTIVITY ----------
st.subheader("4. Partial Productivity Ratios (Output per Input Factor)")
pp_rows = []
for _, r in in_clean.iterrows():
    o1 = m["c3"] / r["Q1"] if r["Q1"] else float("nan")
    o2 = m["c7"] / r["Q2"] if r["Q2"] else float("nan")
    idx = o2 / o1 if o1 else float("nan")
    pp_rows.append({
        "Input Factor": r["Item"],
        "Output P1 / Input P1": o1,
        "Output P2 / Input P2": o2,
        "Partial Productivity Index": idx,
    })
st.dataframe(
    pd.DataFrame(pp_rows).style.format({
        "Output P1 / Input P1": "{:.3f}",
        "Output P2 / Input P2": "{:.3f}",
        "Partial Productivity Index": "{:.3f}",
    }),
    use_container_width=True, hide_index=True,
)

# ---------- TABLE 3 & FIGURE 5 ----------
st.subheader("5. Table 3 & Figure 5 — 10-Period Time Series")
ts = calculate_time_series(m, mode=mode)
st.dataframe(
    ts.style.format({
        "Chain index of distribution": "{:.3f}",
        "Annual index of distribution": "{:.3f}",
        "Chain index of productivity": "{:.3f}",
        "Annual index of productivity": "{:.3f}",
        "Surplus value of business (rel.)": "{:.3f}",
    }),
    use_container_width=True, hide_index=True,
)

fig = go.Figure()
fig.add_trace(go.Scatter(x=ts["Period"], y=ts["Chain index of productivity"],
                         mode="lines+markers", name="Productivity",
                         line=dict(dash="dash", color="#1e293b")))
fig.add_trace(go.Scatter(x=ts["Period"], y=ts["Surplus value of business (rel.)"],
                         mode="lines+markers", name="Surplus value (rel.)",
                         line=dict(color="#2563eb", width=3)))
fig.add_trace(go.Scatter(x=ts["Period"], y=ts["Chain index of distribution"],
                         mode="lines+markers", name="Distribution",
                         line=dict(dash="dot", color="#64748b")))
fig.update_layout(
    title="Figure 5. Profitability as a Function of Productivity and Distribution",
    xaxis_title="Period", yaxis_title="Index",
    yaxis=dict(range=[0.90, 1.30]), template="plotly_white", height=450
)
st.plotly_chart(fig, use_container_width=True)

# ---------- EXPORTS ----------
st.subheader("6. Save / Export")
col_a, col_b = st.columns(2)
project_payload = json.dumps({
    "outputs": out_clean.to_dict(orient="records"),
    "inputs": in_clean.to_dict(orient="records")
}, indent=2)
col_a.download_button("Download Project JSON", data=project_payload, file_name="productivity_project.json", mime="application/json")
col_b.download_button("Download Results CSV", data=ts.to_csv(index=False), file_name="productivity_results.csv", mime="text/csv")