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
.block-container {max-width:1450px;padding-top:1.45rem;padding-bottom:3rem;}
[data-testid="stSidebar"]{background:linear-gradient(165deg,#0e1d31,#091522);border-right:1px solid rgba(159,187,217,.14)}
[data-testid="stTabs"] button{font-weight:700;font-size:.91rem;}
h2,h3{letter-spacing:-.025em}
.pulse-hero{padding:32px 37px;margin:0 0 24px;border-radius:23px;
 border:1px solid rgba(75,227,205,.25);
 background:radial-gradient(ellipse at 92% 24%,rgba(65,224,211,.18),transparent 43%),
 radial-gradient(ellipse at 35% 100%,rgba(90,117,239,.15),transparent 48%),
 linear-gradient(118deg,#152941,#0c1b2d 64%,#13263e);
 box-shadow:0 20px 46px rgba(0,0,0,.17)}
.pulse-eyebrow{color:#52e4d4;font-size:.72rem;letter-spacing:.20em;font-weight:800;margin-bottom:14px}
.pulse-hero h1{color:#f1f8ff;font-size:clamp(2rem,4vw,3.35rem);letter-spacing:-.047em;
 line-height:1.05;font-weight:850;margin:0 0 13px}
.pulse-hero h1 span{color:#52e4d4}
.pulse-hero p{color:#b5c5db;max-width:770px;font-size:.99rem;line-height:1.58;margin:0}
.pulse-pills{display:flex;gap:9px;flex-wrap:wrap;margin-top:20px}
.pulse-pills span{border:1px solid rgba(155,188,219,.24);border-radius:100px;
 background:rgba(255,255,255,.04);padding:7px 12px;font-size:.74rem;color:#e1efff}
.pulse-section{color:#52e4d4;letter-spacing:.20em;font-size:.69rem;font-weight:800;margin:19px 0 5px}
.pulse-heading{font-size:1.5rem;font-weight:790;color:#ecf7ff;letter-spacing:-.035em}
.pulse-description{font-size:.85rem;color:#9eb2cc;margin:3px 0 20px}
.pulse-kpi{--accent:#52e4d4;border-top:2px solid var(--accent);
 border-left:1px solid rgba(150,185,220,.17);border-right:1px solid rgba(150,185,220,.17);
 border-bottom:1px solid rgba(150,185,220,.17);
 background:linear-gradient(150deg,#162841,#0d1b2b);border-radius:15px;
 padding:18px 15px;min-height:170px;box-shadow:0 9px 25px rgba(0,0,0,.08)}
.pulse-kpi-label{font-size:.76rem;color:#b0c1d5;font-weight:750;min-height:33px}
.pulse-kpi-value{font-size:clamp(1.5rem,2.5vw,2.3rem);color:#f1f9ff;
 font-weight:840;letter-spacing:-.05em;margin:5px 0}
.pulse-kpi-delta{font-size:.78rem;color:var(--accent);font-weight:750}
.pulse-kpi-foot{font-size:.67rem;color:#859db7;margin-top:10px}
.pulse-note{font-size:.77rem;color:#9bb0ca;margin:12px 0 24px}
.pulse-insight{background:linear-gradient(150deg,#13273f,#0f1c2d);border:1px solid rgba(154,182,213,.16);
 border-radius:15px;padding:20px;min-height:148px}
.pulse-insight-tag{font-size:.67rem;letter-spacing:.18em;font-weight:800;color:#52e4d4}
.pulse-insight-head{color:#f1f8ff;font-size:1.1rem;font-weight:780;margin:8px 0}
.pulse-insight-desc{font-size:.83rem;line-height:1.5;color:#b0c1d5}
[data-testid="stPlotlyChart"]{background:linear-gradient(130deg,rgba(21,38,59,.72),rgba(10,24,42,.53));
 border:1px solid rgba(154,185,216,.14);border-radius:16px;padding:7px}
[data-testid="stDownloadButton"] button{border:1px solid #52e4d4}
@media(max-width:720px){.pulse-hero{padding:23px 19px}.pulse-kpi{min-height:135px}.pulse-kpi-label{min-height:0}}
</style>""",unsafe_allow_html=True)


import html
from datetime import datetime
import plotly.graph_objects as go

ACCENTS = ["#52E4D4","#FF8D9B","#74B2FF","#BCA3FF","#EEC985"]
PLOT_CONFIG = {"displaylogo":False,"responsive":True,
               "modeBarButtonsToRemove":["lasso2d","select2d"]}

def nice_month(month):
    return datetime.strptime(str(month),"%Y-%m").strftime("%b %Y")

def section(number,title,description):
    st.markdown(
        f'<div class="pulse-section">{html.escape(number)}</div>'
        f'<div class="pulse-heading">{html.escape(title)}</div>'
        f'<div class="pulse-description">{html.escape(description)}</div>',
        unsafe_allow_html=True)

def card(name,value,delta,month,accent):
    st.markdown(
        f'<div class="pulse-kpi" style="--accent:{accent}">'
        f'<div class="pulse-kpi-label">{html.escape(name)}</div>'
        f'<div class="pulse-kpi-value">{html.escape(value)}</div>'
        f'<div class="pulse-kpi-delta">{html.escape(delta)}</div>'
        f'<div class="pulse-kpi-foot">LATEST · {html.escape(nice_month(month) if month else "N/A")}</div>'
        '</div>', unsafe_allow_html=True)

def insight(tag,headline,text):
    st.markdown(
        f'<div class="pulse-insight"><div class="pulse-insight-tag">{html.escape(tag)}</div>'
        f'<div class="pulse-insight-head">{html.escape(headline)}</div>'
        f'<div class="pulse-insight-desc">{html.escape(text)}</div></div>',
        unsafe_allow_html=True)

def polish(fig):
    """Transparent, crisp Plotly figures that follow a consistent visual system."""
    axis = str(fig.layout.yaxis.title.text or "")
    col = ("#EEC985" if "USD" in axis or "earnings" in axis.lower() or "wage" in axis.lower()
           else "#FF8D9B" if "Unemployment" in axis or "Percent" in axis
           else "#52E4D4")
    for trace in fig.data:
        if trace.type == "bar":
            trace.marker.color = [
                "#52E4D4" if pd.notna(v) and float(v) >= 0 else "#FF8D9B"
                for v in trace.y
            ]
            trace.marker.line.width = 0
        else:
            trace.line.color = col
            trace.line.width = 3.3
            trace.marker.color = col
            trace.marker.size = 5
            trace.connectgaps = False
    fig.update_layout(
        height=330,paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",showlegend=False,hovermode="x unified",
        font=dict(family="Arial,sans-serif",size=12,color="#9AAFC9"),
        margin=dict(l=58,r=20,t=26,b=48),
        xaxis=dict(showgrid=False,tickformat="%b '%y",zeroline=False,
                   title=None,automargin=True,tickfont=dict(size=11)),
        yaxis=dict(gridcolor="rgba(160,186,216,.12)",zeroline=False,
                   title=None,automargin=True,tickfont=dict(size=11)),
        hoverlabel=dict(bgcolor="#182A41",font_color="#EAF5FF"),
    )
    return fig

@st.cache_data(ttl=3600)
def load_data():
    """Read committed CSV without making network requests on app loading."""
    data = read_csv(CSV)
    info = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    return data, info


if not CSV.exists():
    st.error("Historical data is missing. Run the BLS pipeline first.")
    st.stop()

frame, metadata = load_data()
series = with_changes(frame)
last_date = frame["month"].max()
origin = metadata.get("data_origin", "Unknown")
st.markdown(
    '<div class="pulse-hero"><div class="pulse-eyebrow">THE U.S. ECONOMY / OFFICIAL LABOR STATISTICS</div>'
    '<h1>Labor Market <span>Pulse.</span></h1>'
    '<p>Economic intelligence made clear. Follow payroll trends, unemployment, workforce participation and earnings through official monthly data.</p>'
    '<div class="pulse-pills">'
    f'<span>◉ Latest: {html.escape(nice_month(last_date))}</span>'
    f'<span>◇ {len(frame)} months of history</span>'
    '<span>◆ Five national indicators</span>'
    f'<span>↻ {"Direct BLS API" if origin == "BLS Public Data API" else "Historical BLS snapshot"}</span>'
    '</div></div>',unsafe_allow_html=True)
if origin != "BLS Public Data API":
    st.warning("The initial historical snapshot was obtained from BLS-published series via FRED. Run the scheduled BLS API workflow to refresh it directly.")

st.sidebar.markdown("### ◈ LABOR MARKET PULSE")
st.sidebar.caption("Official data · simple explanations")
st.sidebar.divider()
months = frame["month"].tolist()
start_month, end_month = st.sidebar.select_slider(
    "Reference months", options=months, value=(months[max(0,len(months)-24)], months[-1])
)
selected = st.sidebar.multiselect(
    "Choose indicators",
    list(LABELS),
    default=list(LABELS),
    format_func=lambda item: LABELS[item],
)
filtered = series[series["month"].between(start_month, end_month)].copy()

section("01 / Executive snapshot","The labor market in five numbers",
        "Latest monthly readings and changes versus the immediately preceding calendar month.")
cols = st.columns(5,gap="small")
for idx,(col,metric) in enumerate(zip(cols,VALUE_COLUMNS)):
    value,delta,reference = last_month_delta(frame,metric)
    if value is None:
        formatted,comparison="—","Observation unavailable"
    elif metric == VALUE_COLUMNS[0]:
        formatted=f"{value/1000:,.2f}M"
        comparison=(f"{delta:+,.0f}K vs prior month" if delta is not None else "No adjacent-month comparison")
    elif metric == VALUE_COLUMNS[4]:
        formatted="$"+f"{value:.2f}"
        comparison=("$"+f"{delta:+.2f} vs prior month" if delta is not None else "No adjacent-month comparison")
    else:
        formatted=f"{value:.1f}%"
        comparison=(f"{delta:+.1f} pp vs prior month" if delta is not None else "No adjacent-month comparison")
    with col:
        card(LABELS[metric],formatted,comparison,reference,ACCENTS[idx])
st.markdown('<div class="pulse-note">Payroll totals appear in millions (M), monthly payroll changes in thousands (K); rate changes are percentage points (pp). All observations are seasonally adjusted and subject to revisions.</div>',unsafe_allow_html=True)

tab_overview, tab_jobs, tab_wages, tab_quality, tab_download = st.tabs(
    ["✦ Overview", "▥ Jobs & unemployment", "◇ Wages & workforce", "◈ Data quality", "↓ Data download"]
)

with tab_overview:
    section("02 / Monthly trends","What is changing?",
        f"Interactive charts from {nice_month(start_month)} to {nice_month(end_month)}. Hover, zoom or pan to explore.")
    left,right=st.columns(2,gap="large")
    with left:
        st.markdown("#### Payroll employment")
        st.caption("Total nonfarm jobs · thousands")
        chart=px.line(filtered,x="date",y=VALUE_COLUMNS[0],markers=True,
            labels={"date":"Month",VALUE_COLUMNS[0]:"Thousands of jobs"})
        st.plotly_chart(key="overview_payroll", polish(chart),theme=None,use_container_width=True,config=PLOT_CONFIG)
    with right:
        st.markdown("#### Unemployment rate")
        st.caption("Civilian labor force unemployed · percent")
        chart=px.line(filtered,x="date",y=VALUE_COLUMNS[1],markers=True,
            labels={"date":"Month",VALUE_COLUMNS[1]:"Unemployment rate (%)"})
        st.plotly_chart(key="overview_unemployment", polish(chart),theme=None,use_container_width=True,config=PLOT_CONFIG)
    left,right=st.columns(2,gap="large")
    with left:
        st.markdown("#### Monthly jobs gained or lost")
        st.caption("Teal: increase · coral: decrease")
        metric=VALUE_COLUMNS[0]+"_mom"
        chart=px.bar(filtered,x="date",y=metric,
            labels={"date":"Month",metric:"Payroll change (thousands)"})
        st.plotly_chart(key="overview_monthly_change", polish(chart),theme=None,use_container_width=True,config=PLOT_CONFIG)
    with right:
        st.markdown("#### Hourly earnings")
        st.caption("Average nominal private-sector hourly wage")
        chart=px.line(filtered,x="date",y=VALUE_COLUMNS[4],markers=True,
            labels={"date":"Month",VALUE_COLUMNS[4]:"USD/hour"})
        st.plotly_chart(key="overview_hourly_earnings", polish(chart),theme=None,use_container_width=True,config=PLOT_CONFIG)
    section("03 / Key takeaways","The latest reading",
        "Descriptive statistics only; no causal conclusions or forecasts are implied.")
    jc,jd,jm=last_month_delta(frame,VALUE_COLUMNS[0])
    uc,ud,um=last_month_delta(frame,VALUE_COLUMNS[1])
    wc,wd,wm=last_month_delta(frame,VALUE_COLUMNS[4])
    summaries=st.columns(3)
    with summaries[0]:
        insight("PAYROLL CHANGE",f"{jd:+,.0f}K jobs" if jd is not None else "N/A",
                f"Net payroll change in {nice_month(jm)}." if jm else "No published observation.")
    with summaries[1]:
        insight("UNEMPLOYMENT",f"{uc:.1f}% jobless rate" if uc is not None else "N/A",
                f"Monthly change of {ud:+.1f} percentage points." if ud is not None else "Immediate prior-month comparison unavailable.")
    with summaries[2]:
        insight("PRIVATE WAGES","$"+f"{wc:.2f} per hour" if wc is not None else "N/A",
                "Monthly change of $"+f"{wd:+.2f}." if wd is not None else "Immediate prior-month comparison unavailable.")


with tab_jobs:
    if VALUE_COLUMNS[0] in selected:
        st.subheader("Total nonfarm payroll employment")
        fig = px.line(filtered, x="date", y=VALUE_COLUMNS[0], markers=True,
                      labels={"date": "Month", VALUE_COLUMNS[0]: "Thousands of jobs"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(key="jobs_payroll_level", polish(fig), theme=None, use_container_width=True, config=PLOT_CONFIG)
        st.subheader("Monthly payroll change")
        st.caption("Changes measured in thousands of jobs versus the preceding calendar month")
        fig = px.bar(filtered, x="date", y=f"{VALUE_COLUMNS[0]}_mom",
                     labels={"date": "Month", f"{VALUE_COLUMNS[0]}_mom": "Job change (thousands)"})
        st.plotly_chart(key="jobs_monthly_change", polish(fig), theme=None, use_container_width=True, config=PLOT_CONFIG)
    if VALUE_COLUMNS[1] in selected:
        st.subheader("Unemployment rate")
        fig = px.line(filtered, x="date", y=VALUE_COLUMNS[1], markers=True,
                      labels={"date": "Month", VALUE_COLUMNS[1]: "Percent"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(key="jobs_unemployment", polish(fig), theme=None, use_container_width=True, config=PLOT_CONFIG)

with tab_wages:
    for metric in VALUE_COLUMNS[2:]:
        if metric not in selected:
            continue
        st.subheader(LABELS[metric])
        fig = px.line(filtered, x="date", y=metric, markers=True,
                      labels={"date": "Month", metric: UNITS[metric]})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(key=f"workforce_{metric}", polish(fig), theme=None, use_container_width=True, config=PLOT_CONFIG)
    if VALUE_COLUMNS[4] in selected:
        st.subheader("Year-over-year nominal wage growth")
        name = f"{VALUE_COLUMNS[4]}_yoy_pct"
        fig = px.line(filtered, x="date", y=name, markers=True,
                      labels={"date": "Month", name: "Year-over-year growth (%)"})
        fig.update_traces(connectgaps=False)
        st.plotly_chart(key="workforce_wage_growth", polish(fig), theme=None, use_container_width=True, config=PLOT_CONFIG)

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
st.caption(f"U.S. Labor Market Pulse · Last reference month: {nice_month(last_date)} · "
           "Source: U.S. Bureau of Labor Statistics · "
           "University of Nebraska at Omaha · ECON 8320 · Descriptive statistics only.")
