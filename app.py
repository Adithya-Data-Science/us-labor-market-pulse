"""Streamlit visualizations reading committed historical data only."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics import last_month_delta, with_changes
from src.pipeline import VALUE_COLUMNS, read_csv

ROOT = Path(__file__).resolve().parent
CSV = ROOT / "data" / "labor_market.csv"
META = ROOT / "data" / "metadata.json"
LABELS = {
    VALUE_COLUMNS[0]: "Total nonfarm payroll employment",
    VALUE_COLUMNS[1]: "Unemployment rate",
    VALUE_COLUMNS[2]: "Labor force participation",
    VALUE_COLUMNS[3]: "Employment-population ratio",
    VALUE_COLUMNS[4]: "Average hourly earnings · private sector",
}
UNITS = {
    VALUE_COLUMNS[0]: "Thousands of jobs",
    VALUE_COLUMNS[1]: "%",
    VALUE_COLUMNS[2]: "%",
    VALUE_COLUMNS[3]: "%",
    VALUE_COLUMNS[4]: "USD/hour",
}

st.set_page_config(page_title="U.S. Labor Market Pulse", page_icon="📈", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 1.8rem; max-width: 1300px;}
[data-testid="stMetric"] {padding: 14px 12px; border-radius: 12px; border: 1px solid rgba(128,140,160,.18);}
</style>""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load_data():
    """Read committed CSV without making network requests on app loading."""
    data = read_csv(CSV)
    info = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    return data, info


st.title("📈 U.S. Labor Market Pulse")
st.caption("Official U.S. employment, unemployment and wage trends · Seasonally adjusted · BLS")
if not CSV.exists():
    st.error("Historical data is missing. Run the BLS pipeline first.")
    st.stop()

frame, metadata = load_data()
series = with_changes(frame)
last_date = frame["month"].max()
origin = metadata.get("data_origin", "Unknown")
st.info(f"Latest reference month: **{last_date}** · Source: **{origin}** · Values may be revised")
if origin != "BLS Public Data API":
    st.warning("The initial historical snapshot was obtained from BLS-published series via FRED. Run the scheduled BLS API workflow to refresh it directly.")

st.sidebar.header("Explore")
months = frame["month"].tolist()
start_month, end_month = st.sidebar.select_slider(
    "Reference months", options=months, value=(months[0], months[-1])
)
selected = st.sidebar.multiselect(
    "Choose indicators",
    list(LABELS),
    default=list(LABELS),
    format_func=lambda item: LABELS[item],
)
filtered = series[series["month"].between(start_month, end_month)].copy()

st.subheader("Latest indicators")
cols = st.columns(5)
for col, metric in zip(cols, VALUE_COLUMNS):
    value, delta, reference = last_month_delta(frame, metric)
    if value is None:
        col.metric(LABELS[metric], "Unavailable")
        continue
    if metric == VALUE_COLUMNS[0]:
        label = f"{value:,.0f}K"
        delta_label = None if delta is None else f"{delta:+,.0f}K"
    elif metric == VALUE_COLUMNS[4]:
        label = "$" + f"{value:.2f}"
        delta_label = None if delta is None else "$" + f"{delta:+.2f}"
    else:
        label = f"{value:.1f}%"
        delta_label = None if delta is None else f"{delta:+.1f} pp"
    col.metric(
        LABELS[metric],
        label,
        delta=delta_label,
        delta_color="off",
        help=f"Latest observation: {reference}. Change is versus immediately preceding calendar month.",
    )

st.divider()
tab_jobs, tab_wages, tab_quality, tab_download = st.tabs(
    ["Jobs and unemployment", "Wages and participation", "Data quality", "Download"]
)

with tab_jobs:
    if VALUE_COLUMNS[0] in selected:
        st.subheader("Total nonfarm payroll employment")
        fig = px.line(filtered, x="date", y=VALUE_COLUMNS[0], markers=True,
                      labels={"date": "Month", VALUE_COLUMNS[0]: "Thousands of jobs"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(fig, use_container_width=True)
        st.subheader("Monthly payroll change")
        st.caption("Changes measured in thousands of jobs versus the preceding calendar month")
        fig = px.bar(filtered, x="date", y=f"{VALUE_COLUMNS[0]}_mom",
                     labels={"date": "Month", f"{VALUE_COLUMNS[0]}_mom": "Job change (thousands)"})
        st.plotly_chart(fig, use_container_width=True)
    if VALUE_COLUMNS[1] in selected:
        st.subheader("Unemployment rate")
        fig = px.line(filtered, x="date", y=VALUE_COLUMNS[1], markers=True,
                      labels={"date": "Month", VALUE_COLUMNS[1]: "Percent"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(fig, use_container_width=True)

with tab_wages:
    for metric in VALUE_COLUMNS[2:]:
        if metric not in selected:
            continue
        st.subheader(LABELS[metric])
        fig = px.line(filtered, x="date", y=metric, markers=True,
                      labels={"date": "Month", metric: UNITS[metric]})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(fig, use_container_width=True)
    if VALUE_COLUMNS[4] in selected:
        st.subheader("Year-over-year nominal wage growth")
        name = f"{VALUE_COLUMNS[4]}_yoy_pct"
        fig = px.line(filtered, x="date", y=name, markers=True,
                      labels={"date": "Month", name: "Year-over-year growth (%)"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(fig, use_container_width=True)

with tab_quality:
    st.subheader("Coverage and missing observations")
    st.caption("Values are never estimated or interpolated. The October 2025 household survey was not collected.")
    table = pd.DataFrame({
        "Indicator": [LABELS[c] for c in VALUE_COLUMNS],
        "Missing months": [int(frame[c].isna().sum()) for c in VALUE_COLUMNS],
    })
    st.dataframe(table, hide_index=True, use_container_width=True)
    gaps = frame.loc[frame[VALUE_COLUMNS].isna().any(axis=1), ["month", *VALUE_COLUMNS]]
    if not gaps.empty:
        st.dataframe(gaps, hide_index=True, use_container_width=True)
    st.markdown("Sources: [BLS](https://www.bls.gov/developers/home.htm) · [Employment Situation](https://www.bls.gov/news.release/empsit.htm) · [FRED](https://fred.stlouisfed.org/)")
    st.json(metadata, expanded=False)

with tab_download:
    st.subheader("Processed monthly observations")
    st.dataframe(frame.loc[frame["month"].between(start_month, end_month)],
                 hide_index=True, use_container_width=True)
    st.download_button(
        "Download filtered CSV",
        filtered[["month", *VALUE_COLUMNS]].to_csv(index=False).encode("utf-8"),
        file_name="us_labor_market_pulse.csv",
        mime="text/csv",
    )
    st.caption("The dashboard reads only committed CSV data. GitHub Actions handles collection.")

st.divider()
st.caption("ECON 8320 academic project · University of Nebraska at Omaha · Descriptive statistics only.")
