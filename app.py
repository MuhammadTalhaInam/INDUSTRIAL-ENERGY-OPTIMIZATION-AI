
import sys
import json
import hashlib
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.forecasting_engine import IndustrialForecastingEngine
from services.operational_workflow import OperationalWorkflow
from services.operations_gateway import QualityGatedOperationsRunner

st.set_page_config(
    page_title="Industrial Energy Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# PREMIUM DARK DESIGN SYSTEM
# ============================================================

st.markdown(r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --bg: #070B14;
    --panel: #0D1726;
    --panel2: #112238;
    --border: rgba(130,165,205,.16);
    --text: #EDF4FF;
    --muted: #91A4BB;
    --cyan: #29D3E2;
    --blue: #5685FF;
    --purple: #9B7BFF;
    --green: #38D9A9;
    --amber: #FFBD66;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
      radial-gradient(ellipse at 78% 0%, rgba(25,91,133,.19), transparent 35%),
      radial-gradient(ellipse at 5% 45%, rgba(62,54,130,.10), transparent 30%),
      var(--bg);
    color: var(--text);
}

/* Hide Streamlit top toolbar/header */
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 0 !important;
    min-height: 0 !important;
    visibility: hidden !important;
}
[data-testid="stToolbar"],
[data-testid="stDecoration"],
#MainMenu,
.stDeployButton,
[data-testid="stStatusWidget"] {
    display: none !important;
}

.block-container {
    max-width: 1680px;
    padding-top: 1.2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0B1524,#09111E);
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] > div {
    padding-top: 1.3rem;
}
.sidebar-brand {
    padding: 10px 8px 22px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
}
.brand-mark {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #F3F7FF;
    font-family: 'Space Grotesk',sans-serif;
    font-weight: 700;
    font-size: 1rem;
}
.brand-icon {
    width: 35px;
    height: 35px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 11px;
    color: #06131D;
    background: linear-gradient(135deg,#38E0D0,#4D8BFF);
    font-size: 19px;
}
.brand-sub {
    margin: 8px 0 0 45px;
    color: #8095AD;
    font-size: .65rem;
    letter-spacing: 1.5px;
    font-weight: 700;
}
.sidebar-label {
    color: #7188A3;
    font-size: .66rem;
    letter-spacing: 1.6px;
    font-weight: 800;
    margin: 16px 0 9px 4px;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] > label {
    display: none;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    gap: 5px;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 8px 10px;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(76,133,190,.10);
    border-color: rgba(95,157,220,.18);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(100deg,rgba(29,190,207,.16),rgba(72,112,235,.15));
    border: 1px solid rgba(54,203,220,.28);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #C7D5E7;
    font-size: .85rem;
    font-weight: 600;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
    color: #F4FBFF;
}
.status-panel {
    margin-top: 12px;
    padding: 13px;
    border-radius: 12px;
    background: rgba(20,184,132,.09);
    border: 1px solid rgba(56,217,169,.20);
}
.status-text {
    color: #8CE9C9;
    font-size: .77rem;
    font-weight: 700;
}

/* Hero */
.hero-shell {
    position: relative;
    overflow: hidden;
    padding: 28px 30px;
    border-radius: 20px;
    border: 1px solid rgba(73,151,190,.25);
    background:
      radial-gradient(circle at 90% 15%,rgba(35,191,204,.17),transparent 28%),
      linear-gradient(115deg,#10243B,#101C30 56%,#122C40);
    margin-bottom: 23px;
}
.eyebrow {
    color: var(--cyan);
    font-size: .68rem;
    letter-spacing: 2px;
    font-weight: 800;
    margin-bottom: 8px;
}
.hero-title {
    color: #F4F8FF;
    font-family: 'Space Grotesk',sans-serif;
    font-size: clamp(1.7rem,3vw,2.35rem);
    font-weight: 700;
    margin: 0;
}
.hero-copy {
    color: #A9BED3;
    margin-top: 8px;
    font-size: .92rem;
}
.hero-tag {
    display: inline-block;
    margin-top: 16px;
    padding: 6px 10px;
    border-radius: 20px;
    color: #9DEAF0;
    background: rgba(32,190,202,.10);
    border: 1px solid rgba(32,190,202,.20);
    font-size: .67rem;
    font-weight: 700;
    letter-spacing: .8px;
}

/* Sections and cards */
.section-head {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #EAF2FF;
    font-family: 'Space Grotesk',sans-serif;
    font-size: 1.1rem;
    font-weight: 700;
    margin: 22px 0 12px;
}
.section-head:before {
    content: "";
    width: 4px;
    height: 19px;
    border-radius: 4px;
    background: linear-gradient(180deg,var(--cyan),var(--blue));
}
.section-note {
    color: #8297AF;
    font-size: .77rem;
    margin: -5px 0 13px 14px;
}
.kpi-card {
    position: relative;
    overflow: hidden;
    min-height: 137px;
    padding: 17px 16px;
    border: 1px solid var(--border);
    border-radius: 15px;
    background: linear-gradient(145deg,#13253B,#0C1828);
}
.kpi-top {
    display: flex;
    justify-content: space-between;
    color: #A3B6CA;
    font-size: .73rem;
    font-weight: 600;
}
.kpi-icon {
    color: var(--accent);
    font-size: 1.05rem;
}
.kpi-value {
    color: #F2F7FF;
    font-family: 'Space Grotesk',sans-serif;
    font-size: clamp(1.3rem,2vw,1.7rem);
    font-weight: 700;
    margin-top: 13px;
}
.kpi-foot {
    color: #8198B1;
    font-size: .70rem;
    margin-top: 4px;
}
.insight-card {
    height: 100%;
    background: linear-gradient(145deg,#112539,#0C1828);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
}
.insight-label {
    color: #8FA5BC;
    font-size: .69rem;
    font-weight: 700;
    letter-spacing: .7px;
    text-transform: uppercase;
}
.insight-value {
    color: #F1F7FF;
    font-family: 'Space Grotesk',sans-serif;
    font-size: 1.2rem;
    font-weight: 700;
    margin-top: 8px;
}
.insight-copy {
    color: #91A6BD;
    font-size: .75rem;
    margin-top: 5px;
    line-height: 1.45;
}
div[data-testid="stMetric"] {
    background: #102037;
    border: 1px solid var(--border);
    padding: 13px 15px;
    border-radius: 13px;
}
div[data-testid="stMetricLabel"] {
    color: #A1B4C9;
}
div[data-testid="stMetricValue"] {
    color: #F2F7FF;
    font-family: 'Space Grotesk',sans-serif;
}
.stButton button {
    border: 1px solid rgba(48,205,218,.35);
    border-radius: 10px;
    background: linear-gradient(100deg,#087E91,#315DD5);
    color: white;
    font-weight: 700;
    min-height: 42px;
}
.stButton button:hover {
    border-color: #54E2E8;
    color: white;
}
.footer-note {
    color: #71869D;
    font-size: .72rem;
    text-align: center;
    padding: 18px 0 5px;
}
hr {
    border-color: var(--border);
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# PREMIUM_UI_TRANSFORMATION_V1
# Enterprise Industrial Intelligence Design Layer
# ============================================================

st.markdown(r"""
<style>

/* ---------- GLOBAL CANVAS ---------- */

:root {
    --premium-bg: #070D18;
    --premium-panel: #101C2C;
    --premium-panel-soft: #132238;
    --premium-border: rgba(145, 180, 215, 0.13);
    --premium-text: #F1F6FC;
    --premium-muted: #91A5BC;
    --premium-cyan: #35D6D0;
    --premium-blue: #5B9CFF;
    --premium-green: #42D6A0;
}

.stApp {
    background:
        radial-gradient(
            ellipse at 85% 0%,
            rgba(34, 150, 180, 0.13),
            transparent 36%
        ),
        radial-gradient(
            ellipse at 0% 55%,
            rgba(73, 88, 180, 0.10),
            transparent 32%
        ),
        var(--premium-bg) !important;
    color: var(--premium-text);
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stAppViewContainer"] {
    background: transparent;
}

[data-testid="stMainBlockContainer"] {
    max-width: 1600px;
    padding-top: 2rem;
    padding-bottom: 3rem;
    padding-left: clamp(1.2rem, 3vw, 3rem);
    padding-right: clamp(1.2rem, 3vw, 3rem);
}

/* ---------- SIDEBAR ---------- */

section[data-testid="stSidebar"] {
    background:
        linear-gradient(
            180deg,
            #0C192A 0%,
            #091321 55%,
            #08111E 100%
        ) !important;
    border-right: 1px solid rgba(105, 160, 205, 0.17);
}

section[data-testid="stSidebar"] > div {
    padding: 1.5rem 1rem 1.5rem;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 11px !important;
    padding: 0.62rem 0.75rem !important;
    margin: 3px 0;
    transition: all 180ms ease;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(57, 143, 180, 0.13) !important;
    border-color: rgba(65, 198, 211, 0.20) !important;
    transform: translateX(2px);
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background:
        linear-gradient(
            100deg,
            rgba(39, 197, 198, 0.19),
            rgba(72, 119, 225, 0.16)
        ) !important;
    border: 1px solid rgba(54, 211, 207, 0.31) !important;
    box-shadow: inset 3px 0 0 #35D6D0;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    font-weight: 600;
    letter-spacing: 0.1px;
}

/* ---------- HERO PANEL ---------- */

.hero {
    position: relative;
    overflow: hidden;
    border-radius: 22px !important;
    border: 1px solid rgba(86, 191, 205, 0.28) !important;
    background:
        radial-gradient(
            circle at 88% 15%,
            rgba(39, 212, 202, 0.21),
            transparent 30%
        ),
        radial-gradient(
            circle at 65% 100%,
            rgba(65, 112, 226, 0.15),
            transparent 35%
        ),
        linear-gradient(
            115deg,
            #112943,
            #102137 55%,
            #102B3D
        ) !important;
    box-shadow: 0 15px 45px rgba(0, 0, 0, 0.18);
}

/* ---------- KPI CARDS ---------- */

.kpi-card {
    position: relative;
    overflow: hidden;
    min-height: 145px;
    padding: 19px 19px 17px !important;
    border-radius: 17px !important;
    border: 1px solid rgba(130, 169, 208, 0.17) !important;
    background:
        linear-gradient(
            145deg,
            rgba(22, 40, 61, 0.97),
            rgba(13, 27, 43, 0.98)
        ) !important;
    box-shadow:
        0 8px 25px rgba(0, 0, 0, 0.17),
        inset 0 1px 0 rgba(255,255,255,0.025);
    transition: transform 180ms ease, border-color 180ms ease,
                box-shadow 180ms ease;
}

.kpi-card:hover {
    transform: translateY(-3px);
    border-color: rgba(53, 214, 208, 0.43) !important;
    box-shadow: 0 13px 30px rgba(0, 0, 0, 0.25);
}

.kpi-value {
    letter-spacing: -1.2px !important;
    font-weight: 800 !important;
    font-size: clamp(1.55rem, 2vw, 2.05rem) !important;
    line-height: 1.2;
    font-family: 'Space Grotesk', sans-serif;
}

.kpi-top {
    color: #A9BDD1 !important;
    font-weight: 600;
    letter-spacing: 0.35px;
}

.kpi-icon {
    border-radius: 10px !important;
    background: rgba(53, 214, 208, 0.11) !important;
    border: 1px solid rgba(53, 214, 208, 0.17);
}

/* ---------- SECTION HEADINGS ---------- */

.section-head {
    color: #F1F6FF !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.27rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.35px;
    margin-top: 1.9rem !important;
    margin-bottom: 0.45rem !important;
}

.section-note {
    color: #91A6BD !important;
    font-size: 0.88rem !important;
    line-height: 1.65;
    margin-bottom: 1.15rem !important;
}

.insight-card {
    border-radius: 16px !important;
    background: linear-gradient(
        145deg,
        rgba(23, 43, 64, 0.97),
        rgba(14, 29, 46, 0.97)
    ) !important;
    border: 1px solid rgba(123, 169, 206, 0.17) !important;
    padding: 19px !important;
    transition: border-color 180ms ease, transform 180ms ease;
}

.insight-card:hover {
    border-color: rgba(53, 214, 208, 0.36) !important;
    transform: translateY(-2px);
}

/* ---------- STREAMLIT METRICS ---------- */

[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        rgba(20, 39, 60, 0.96),
        rgba(13, 27, 43, 0.97)
    );
    border: 1px solid var(--premium-border);
    border-radius: 15px;
    padding: 16px 17px;
    box-shadow: 0 7px 20px rgba(0,0,0,0.12);
}

[data-testid="stMetricLabel"] {
    color: #A3B8CE !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #F4F8FF !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700 !important;
}

/* ---------- CHARTS AND DATAFRAMES ---------- */

[data-testid="stPlotlyChart"] {
    border: 1px solid rgba(120, 164, 205, 0.14);
    border-radius: 16px;
    padding: 7px 7px 2px;
    background: rgba(14, 27, 43, 0.48);
}

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid rgba(120, 164, 205, 0.18);
    border-radius: 13px;
    overflow: hidden;
}

/* ---------- INPUTS ---------- */

.stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div,
.stDateInput [data-baseweb="input"],
.stTextInput [data-baseweb="input"],
.stNumberInput [data-baseweb="input"] {
    background: #101F31 !important;
    border-color: rgba(125, 164, 202, 0.23) !important;
    border-radius: 10px !important;
}

[data-baseweb="popover"] {
    border: 1px solid rgba(77, 159, 190, 0.25) !important;
    border-radius: 12px !important;
}

/* ---------- BUTTONS ---------- */

.stButton > button,
.stDownloadButton > button {
    border-radius: 10px !important;
    border: 1px solid rgba(66, 205, 206, 0.31) !important;
    background: linear-gradient(
        110deg,
        #126E78,
        #245A91
    ) !important;
    color: #F6FCFF !important;
    font-weight: 700 !important;
    min-height: 2.55rem;
    padding: 0.45rem 1.05rem !important;
    box-shadow: 0 5px 16px rgba(15, 110, 130, 0.16);
    transition: all 180ms ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: #4BE0D5 !important;
    background: linear-gradient(
        110deg,
        #16848C,
        #2D70AC
    ) !important;
    transform: translateY(-1px);
}

/* ---------- EXPANDERS ---------- */

[data-testid="stExpander"] {
    border: 1px solid rgba(124, 166, 204, 0.17) !important;
    border-radius: 13px !important;
    background: rgba(15, 30, 47, 0.60);
}

/* ---------- ALERTS ---------- */

[data-testid="stAlert"] {
    border-radius: 12px !important;
    border-width: 1px !important;
}

/* ---------- TYPOGRAPHY ---------- */

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: -0.45px;
}

p, label, [data-testid="stCaptionContainer"] {
    line-height: 1.55;
}

/* ---------- RESPONSIVE ---------- */

@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"] {
        padding: 1.1rem 1rem 2rem;
    }

    .hero {
        padding: 20px !important;
        border-radius: 16px !important;
    }

    .kpi-card {
        min-height: 125px;
        padding: 15px !important;
    }

    .section-head {
        font-size: 1.12rem !important;
    }
}

</style>
""", unsafe_allow_html=True)




# ============================================================
# SHARED POSTGRESQL ENGINE
# Process-level engine cache; workflow and runner remain
# session-specific. The password is excluded from cache arguments.
# ============================================================

@st.cache_resource(show_spinner=False)
def get_shared_operations_database_engine(
    database_url_fingerprint,
    _database_url
):
    from sqlalchemy.engine import make_url
    from services.database.session import create_database_engine

    parsed_url = make_url(_database_url)

    return create_database_engine(url=parsed_url)


# ============================================================
# LOAD DATA AND MODEL
# ============================================================

@st.cache_resource
def load_engine():
    return IndustrialForecastingEngine(
        ROOT / "models" / "industrial_energy_forecasting_model.joblib"
    )


@st.cache_data
def load_data():
    frame = pd.read_csv(ROOT / "data" / "historical_energy_data.csv")
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="raise")
    return frame.sort_values("timestamp").reset_index(drop=True)


@st.cache_data
def load_metadata():
    with open(ROOT / "config" / "model_metadata.json", "r", encoding="utf-8") as f:
        return json.load(f)


try:
    engine = load_engine()
    data = load_data()
    metadata = load_metadata()
except Exception as exc:
    st.error("Application initialization failed. Please contact support.")
    st.stop()


REQUIRED = [
    "timestamp",
    "Usage_kWh",
    "CO2(tCO2)",
    "Load_Type",
    "Lagging_Current_Reactive.Power_kVarh",
    "Leading_Current_Reactive_Power_kVarh",
    "Lagging_Current_Power_Factor",
    "Leading_Current_Power_Factor"
]

missing = [col for col in REQUIRED if col not in data.columns]

if missing:
    st.error(f"Dataset is missing columns: {missing}")
    st.stop()

data["hour"] = data["timestamp"].dt.hour
data["month"] = data["timestamp"].dt.month
data["day_name"] = data["timestamp"].dt.day_name()
data["interval_power_kw"] = data["Usage_kWh"] * 4


# ============================================================
# REUSABLE HELPERS
# ============================================================

def section(title, note=None):
    st.markdown(
        f'<div class="section-head">{title}</div>',
        unsafe_allow_html=True
    )
    if note:
        st.markdown(
            f'<div class="section-note">{note}</div>',
            unsafe_allow_html=True
        )


def metric_card(label, value, foot, icon, accent):
    st.markdown(
        f"""
        <div class="kpi-card" style="--accent:{accent};">
          <div class="kpi-top">
            <span>{label}</span>
            <span class="kpi-icon">{icon}</span>
          </div>
          <div class="kpi-value">{value}</div>
          <div class="kpi-foot">{foot}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def insight_card(label, value, copy):
    st.markdown(
        f"""
        <div class="insight-card">
          <div class="insight-label">{label}</div>
          <div class="insight-value">{value}</div>
          <div class="insight-copy">{copy}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def style_figure(fig, height=330, show_legend=True):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#A9BBD0",
            size=11
        ),
        margin=dict(l=12, r=12, t=38, b=12),
        height=height,
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="rgba(130,165,205,.13)"
    )
    fig.update_yaxes(
        gridcolor="rgba(130,165,205,.10)",
        zeroline=False
    )
    return fig


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.markdown("""
<div class="sidebar-brand">
  <div class="brand-mark">
    <span class="brand-icon">⚡</span>
    INDUSTRIAL ENERGY AI
  </div>
  <div class="brand-sub">PLANT INTELLIGENCE PLATFORM</div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown(
    '<div class="sidebar-label">WORKSPACE</div>',
    unsafe_allow_html=True
)

pages = [
    "Executive Overview",
    "Energy Forecasting",
    "Anomaly Intelligence",
    "Peak Demand",
    "Power Quality",
    "Carbon Intelligence",
    "What-If Simulator",
    "Operations Command Center"
]

page = st.sidebar.radio(
    "Navigation",
    pages,
    label_visibility="collapsed",
    key="main_navigation"
)

st.sidebar.markdown(
    '<div class="sidebar-label">SYSTEM STATUS</div>',
    unsafe_allow_html=True
)

st.sidebar.markdown(
    f"""
    <div class="status-panel">
      <div class="status-text">● {engine.model_name} MODEL LOADED</div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.caption("Forecast horizon · 15 minutes")
st.sidebar.caption("Historical dataset · 2018")
st.sidebar.caption(f"Records · {len(data):,}")
st.sidebar.divider()
st.sidebar.caption("INDUSTRIAL ENERGY INTELLIGENCE")
st.sidebar.caption("Decision-support analytics · v1.1")


# ============================================================

# BLACK_YELLOW_COMMAND_CENTER_V1
st.markdown(r"""
<style>
:root {
    --cmd-black: #050505;
    --cmd-panel: #0b0b0b;
    --cmd-yellow: #ffd400;
    --cmd-amber: #ffb800;
    --cmd-white: #f5f5f5;
    --cmd-muted: #969696;
}

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: #050505 !important;
    color: #f5f5f5 !important;
}

[data-testid="stHeader"] {
    background: rgba(5,5,5,0.96) !important;
}

section[data-testid="stSidebar"] {
    background: #080808 !important;
    border-right: 1px solid rgba(255,212,0,.20);
}

section[data-testid="stSidebar"] * {
    color: #eeeeee;
}

h1, h2, h3 {
    color: #ffd400 !important;
    font-family: 'Space Grotesk', sans-serif !important;
}

p, label, span {
    color: inherit;
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg,#111111,#080808) !important;
    border: 1px solid rgba(255,212,0,.30) !important;
    border-radius: 15px !important;
    padding: 19px !important;
    box-shadow: 0 0 15px rgba(255,212,0,.045);
    transition: all .28s ease !important;
}

div[data-testid="stMetric"]:hover {
    border-color: #ffd400 !important;
    box-shadow: 0 0 24px rgba(255,212,0,.19) !important;
    transform: translateY(-4px);
}

div[data-testid="stMetric"] label {
    color: #aaaaaa !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #ffd400 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 800 !important;
    text-shadow: 0 0 12px rgba(255,212,0,.20);
}

div[data-testid="stPlotlyChart"] {
    border: 1px solid rgba(255,212,0,.16);
    border-radius: 15px;
    padding: 5px;
    background: #090909;
}

.stButton > button {
    background: linear-gradient(110deg,#ffd400,#ffb800) !important;
    color: #050505 !important;
    border: 0 !important;
    border-radius: 9px !important;
    font-weight: 800 !important;
    transition: all .25s ease !important;
}

.stButton > button:hover {
    box-shadow: 0 0 22px rgba(255,212,0,.38);
    transform: translateY(-2px);
}

div[data-testid="stExpander"] {
    border: 1px solid rgba(255,212,0,.20) !important;
    border-radius: 12px !important;
}

.cmd-live-panel {
    position: relative;
    overflow: hidden;
    background: linear-gradient(120deg,#101010,#080808 65%,#171300);
    border: 1px solid rgba(255,212,0,.38);
    border-radius: 18px;
    padding: 22px 24px;
    margin: 18px 0 24px 0;
    box-shadow: 0 0 25px rgba(255,212,0,.07),
                inset 0 0 22px rgba(255,212,0,.025);
}

.cmd-live-panel:before {
    content: "";
    position: absolute;
    top: 0;
    left: -60%;
    width: 45%;
    height: 2px;
    background: linear-gradient(90deg,transparent,#ffd400,transparent);
    animation: cmd-scan 4s linear infinite;
}

@keyframes cmd-scan {
    0% { left: -60%; }
    100% { left: 120%; }
}

.cmd-eyebrow {
    color: #ffd400;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 2.5px;
    margin-bottom: 7px;
}

.cmd-heading {
    color: #ffffff;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: .5px;
}

.cmd-subtitle {
    color: #999999;
    font-size: 12px;
    margin-top: 5px;
}

.cmd-status {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: #ffd400;
    font-size: 10px;
    letter-spacing: 1.5px;
    font-weight: 800;
    margin-top: 13px;
}

.cmd-pulse {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #ffd400;
    box-shadow: 0 0 8px #ffd400,0 0 18px #ffd400;
    animation: cmd-pulse 1.5s ease-in-out infinite;
}

@keyframes cmd-pulse {
    0%,100% { opacity: 1; transform: scale(1); }
    50% { opacity: .35; transform: scale(.72); }
}

.cmd-flow {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 23px;
    flex-wrap: wrap;
}

.cmd-node {
    min-width: 105px;
    flex: 1;
    text-align: center;
    background: #101010;
    border: 1px solid rgba(255,212,0,.30);
    border-radius: 11px;
    padding: 13px 7px;
    animation: cmd-node-glow 3s ease-in-out infinite;
}

.cmd-node:nth-child(3) { animation-delay: .5s; }
.cmd-node:nth-child(5) { animation-delay: 1s; }
.cmd-node:nth-child(7) { animation-delay: 1.5s; }

@keyframes cmd-node-glow {
    0%,100% { box-shadow: 0 0 4px rgba(255,212,0,.05); }
    50% { box-shadow: 0 0 17px rgba(255,212,0,.22); }
}

.cmd-node-icon {
    color: #ffd400;
    font-size: 19px;
    margin-bottom: 5px;
}

.cmd-node-title {
    color: #f5f5f5;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1px;
}

.cmd-node-sub {
    color: #929292;
    font-size: 9px;
    margin-top: 4px;
}

.cmd-flow-arrow {
    color: #ffd400;
    font-size: 21px;
    animation: cmd-arrow 1.1s ease-in-out infinite;
}

@keyframes cmd-arrow {
    0%,100% { opacity: .35; transform: translateX(-2px); }
    50% { opacity: 1; transform: translateX(3px); }
}

.cmd-wave {
    width: 100%;
    height: 48px;
    margin-top: 18px;
}

.cmd-wave path {
    fill: none;
    stroke: #ffd400;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-dasharray: 12 8;
    animation: cmd-wave-run 2.5s linear infinite;
    filter: drop-shadow(0 0 5px rgba(255,212,0,.75));
}

@keyframes cmd-wave-run {
    to { stroke-dashoffset: -80; }
}

.cmd-footer {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    border-top: 1px solid rgba(255,212,0,.15);
    padding-top: 12px;
    margin-top: 10px;
    color: #999999;
    font-size: 9px;
    letter-spacing: 1px;
}

@media(max-width:700px) {
    .cmd-flow { gap: 5px; }
    .cmd-node { min-width: 75px; }
    .cmd-flow-arrow { font-size: 13px; }
    .cmd-heading { font-size: 17px; }
}
</style>
""", unsafe_allow_html=True)


# APPLICATION HERO
# ============================================================

st.markdown("""
<div class="hero-shell">
  <div class="eyebrow">INDUSTRIAL ANALYTICS / OPERATIONS INTELLIGENCE</div>
  <h1 class="hero-title">Industrial Energy Intelligence</h1>
  <div class="hero-copy">
    A unified view of energy behaviour, demand patterns,
    predictive insights and optimization opportunities.
  </div>
  <div class="hero-tag">
    ● HISTORICAL DATA MODE &nbsp; | &nbsp; AI-POWERED ANALYTICS
  </div>
</div>
""", unsafe_allow_html=True)


# ============================================================
# EXECUTIVE OVERVIEW
# ============================================================

if page == "Executive Overview":

    # BLACK_YELLOW_EXECUTIVE_FLOW_V1
    st.markdown("""
    <div class="cmd-live-panel">
      <div class="cmd-eyebrow">PLANT INTELLIGENCE / ENERGY NETWORK</div>
      <div class="cmd-heading">Industrial Energy Flow</div>
      <div class="cmd-subtitle">
        Animated visualization · Historical telemetry replay concept
      </div>
      <div class="cmd-status">
        <span class="cmd-pulse"></span>
        SIMULATED SYSTEM ACTIVITY
      </div>

      <div class="cmd-flow">
        <div class="cmd-node">
          <div class="cmd-node-icon">⚡</div>
          <div class="cmd-node-title">ENERGY INPUT</div>
          <div class="cmd-node-sub">Grid supply</div>
        </div>
        <div class="cmd-flow-arrow">›</div>
        <div class="cmd-node">
          <div class="cmd-node-icon">▤</div>
          <div class="cmd-node-title">DISTRIBUTION</div>
          <div class="cmd-node-sub">Power network</div>
        </div>
        <div class="cmd-flow-arrow">›</div>
        <div class="cmd-node">
          <div class="cmd-node-icon">⚙</div>
          <div class="cmd-node-title">PRODUCTION</div>
          <div class="cmd-node-sub">Industrial loads</div>
        </div>
        <div class="cmd-flow-arrow">›</div>
        <div class="cmd-node">
          <div class="cmd-node-icon">◉</div>
          <div class="cmd-node-title">INTELLIGENCE</div>
          <div class="cmd-node-sub">AI monitoring</div>
        </div>
      </div>

      <svg class="cmd-wave" viewBox="0 0 900 48"
           preserveAspectRatio="none">
        <path d="M0 25 L90 25 L110 8 L130 40 L150 25
                 L250 25 L270 12 L290 35 L310 25
                 L410 25 L430 5 L450 43 L470 25
                 L570 25 L590 12 L610 35 L630 25
                 L730 25 L750 7 L770 40 L790 25 L900 25"/>
      </svg>

      <div class="cmd-footer">
        <span>ENERGY NETWORK VISUALIZATION</span>
        <span>HISTORICAL DATA / ANIMATED DISPLAY</span>
        <span>AI DECISION SUPPORT</span>
      </div>
    </div>
    """, unsafe_allow_html=True)



    section(
        "Executive Command Centre",
        "A plant-level snapshot of the available historical energy dataset."
    )

    total_energy = float(data["Usage_kWh"].sum())
    avg_interval = float(data["Usage_kWh"].mean())
    peak_interval = float(data["Usage_kWh"].max())
    peak_kw = peak_interval * 4
    p95 = float(data["Usage_kWh"].quantile(0.95))
    records = len(data)

    c1, c2, c3, c4, c5 = st.columns(5, gap="medium")

    with c1:
        metric_card(
            "RECORDED ENERGY",
            f"{total_energy:,.0f} kWh",
            "Dataset sum",
            "ϟ",
            "#29D3E2"
        )

    with c2:
        metric_card(
            "AVERAGE INTERVAL",
            f"{avg_interval:.2f} kWh",
            "Per 15-minute interval",
            "◷",
            "#5685FF"
        )

    with c3:
        metric_card(
            "PEAK INTERVAL",
            f"{peak_interval:.2f} kWh",
            "Highest recorded interval",
            "▲",
            "#FFBD66"
        )

    with c4:
        metric_card(
            "PEAK EQUIVALENT",
            f"{peak_kw:.1f} kW",
            "Interval energy × 4",
            "⚡",
            "#9B7BFF"
        )

    with c5:
        metric_card(
            "DATA POINTS",
            f"{records:,}",
            "Historical observations",
            "▦",
            "#38D9A9"
        )

    st.write("")

    section(
        "Energy Performance",
        "Explore the historical profile by month and operating pattern."
    )

    month_names = ["All months"] + [
        pd.Timestamp(2000, m, 1).strftime("%B")
        for m in range(1, 13)
    ]

    selected_month = st.selectbox(
        "Time period",
        month_names,
        key="overview_month_filter"
    )

    view = data.copy()

    if selected_month != "All months":
        month_number = month_names.index(selected_month)
        view = view[view["month"] == month_number]

    monthly = (
        data.assign(month_name=data["timestamp"].dt.strftime("%b"))
        .groupby(["month", "month_name"], as_index=False)
        .agg(
            energy_kwh=("Usage_kWh", "sum"),
            average_interval=("Usage_kWh", "mean")
        )
        .sort_values("month")
    )

    hourly = (
        view.groupby("hour", as_index=False)
        .agg(
            avg_energy=("Usage_kWh", "mean"),
            peak_energy=("Usage_kWh", "max")
        )
    )

    weekday_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]

    weekday = (
        view.groupby("day_name", as_index=False)["Usage_kWh"]
        .mean()
        .rename(columns={"Usage_kWh": "average_energy"})
    )

    weekday["day_name"] = pd.Categorical(
        weekday["day_name"],
        categories=weekday_order,
        ordered=True
    )

    weekday = weekday.sort_values("day_name")

    load_mix = (
        view.groupby("Load_Type", as_index=False)["Usage_kWh"]
        .sum()
        .sort_values("Usage_kWh", ascending=False)
    )

    left, right = st.columns([1.55, 1], gap="large")

    with left:
        fig = px.area(
            monthly,
            x="month_name",
            y="energy_kwh",
            markers=True,
            labels={
                "month_name": "Month",
                "energy_kwh": "Recorded energy (kWh)"
            },
            color_discrete_sequence=["#36C9D8"]
        )

        fig.update_traces(
            line=dict(width=3, color="#36C9D8"),
            fillcolor="rgba(54,201,216,.13)",
            marker=dict(size=7, color="#8AEAF0")
        )

        fig.update_layout(title="Monthly Energy Trend")

        st.plotly_chart(
            style_figure(fig, 345, False),
            width="stretch"
        )

    with right:
        fig = px.pie(
            load_mix,
            names="Load_Type",
            values="Usage_kWh",
            hole=.68,
            color_discrete_sequence=[
                "#5685FF", "#29D3E2", "#9B7BFF"
            ]
        )

        fig.update_traces(
            textposition="outside",
            textinfo="percent",
            marker=dict(
                line=dict(color="#0B1422", width=3)
            )
        )

        fig.update_layout(title="Energy by Load Category")

        st.plotly_chart(
            style_figure(fig, 345, True),
            width="stretch"
        )

    left, right = st.columns(2, gap="large")

    with left:
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=hourly["hour"],
            y=hourly["avg_energy"],
            mode="lines+markers",
            name="Average interval",
            line=dict(color="#5685FF", width=3),
            marker=dict(size=6)
        ))

        fig.add_trace(go.Scatter(
            x=hourly["hour"],
            y=hourly["peak_energy"],
            mode="lines",
            name="Peak interval",
            line=dict(color="#FFBD66", width=2, dash="dot")
        ))

        fig.update_layout(
            title="Intraday Energy Profile",
            xaxis_title="Hour of day",
            yaxis_title="Energy (kWh)"
        )

        fig.update_xaxes(dtick=2)

        st.plotly_chart(
            style_figure(fig, 320, True),
            width="stretch"
        )

    with right:
        fig = px.bar(
            weekday,
            x="day_name",
            y="average_energy",
            labels={
                "day_name": "Day",
                "average_energy": "Average interval energy (kWh)"
            },
            color="average_energy",
            color_continuous_scale=[
                "#1A4966", "#29D3E2", "#8B83FF"
            ]
        )

        fig.update_layout(
            title="Average Energy by Day of Week",
            coloraxis_showscale=False
        )

        st.plotly_chart(
            style_figure(fig, 320, False),
            width="stretch"
        )

    # Operational signals
    section(
        "Operational Signals",
        "Descriptive indicators derived from historical observations."
    )

    high_count = int((data["Usage_kWh"] >= p95).sum())
    high_share = high_count / records * 100

    avg_lag_pf = float(
        data["Lagging_Current_Power_Factor"].mean()
    )

    avg_lead_pf = float(
        data["Leading_Current_Power_Factor"].mean()
    )

    avg_co2 = float(data["CO2(tCO2)"].mean())

    a, b, c, d = st.columns(4, gap="medium")

    with a:
        insight_card(
            "95th percentile threshold",
            f"{p95:.2f} kWh",
            f"{high_count:,} intervals ({high_share:.2f}%) are at or above this historical threshold."
        )

    with b:
        insight_card(
            "Average lagging power factor",
            f"{avg_lag_pf:.2f}",
            "Dataset average; low-load behaviour can influence this measure."
        )

    with c:
        insight_card(
            "Average leading power factor",
            f"{avg_lead_pf:.2f}",
            "Dataset average across recorded intervals."
        )

    with d:
        insight_card(
            "Average recorded CO₂",
            f"{avg_co2:.5f}",
            "Source dataset unit per interval; interpretation depends on source semantics."
        )

    # Model evaluation
    section(
        "Model Performance",
        "Held-out chronological test-set results from the validated forecasting experiment."
    )

    metrics = metadata.get("test_metrics", {})

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Selected model",
        metadata.get("selected_model", engine.model_name)
    )

    m2.metric(
        "Test MAE",
        f"{float(metrics.get('test_mae', 0)):.3f} kWh"
    )

    m3.metric(
        "Test RMSE",
        f"{float(metrics.get('test_rmse', 0)):.3f} kWh"
    )

    m4.metric(
        "Test R²",
        f"{float(metrics.get('test_r2', 0)):.4f}"
    )

    st.caption(
        "Model performance describes the reserved historical test period. "
        "It does not establish live plant performance or guarantee future accuracy."
    )

    with st.expander("View historical data sample"):
        st.dataframe(
            view.head(100),
            width="stretch",
            hide_index=True
        )

    st.info(
        "Dataset scope: 2018 historical observations sampled every 15 minutes. "
        "Recorded energy totals and CO₂ values should be interpreted using "
        "the source dataset's measurement semantics. "
        "This dashboard is not connected to live plant sensors."
    )


# ============================================================
# ENERGY FORECASTING
# ============================================================

elif page == "Energy Forecasting":

    import plotly.graph_objects as go
    from io import BytesIO

    section(
        "Energy Forecasting Intelligence",
        "Historical energy patterns, validated machine learning forecasts, "
        "and downloadable technical reports."
    )

    st.write(
        f"Model: **{engine.model_name}**  |  "
        "Forecast horizon: **15 minutes**  |  "
        f"Historical input: **{len(data):,} records**"
    )

    # --------------------------------------------------------
    # Historical data preparation
    # --------------------------------------------------------

    history = data.copy()

    time_column = next(
        (
            col for col in history.columns
            if str(col).strip().lower() in
            ["date", "datetime", "timestamp", "time"]
        ),
        None
    )

    if time_column is not None:
        history["_forecast_time"] = pd.to_datetime(
            history[time_column],
            errors="coerce"
        )
    elif isinstance(history.index, pd.DatetimeIndex):
        history["_forecast_time"] = history.index
    else:
        history["_forecast_time"] = pd.to_datetime(
            history.index,
            errors="coerce"
        )

    history["_forecast_usage"] = pd.to_numeric(
        history["Usage_kWh"],
        errors="coerce"
    )

    history = history.dropna(
        subset=["_forecast_time", "_forecast_usage"]
    ).sort_values("_forecast_time")

    recent = history.tail(96).copy()

    # --------------------------------------------------------
    # Forecast generation
    # --------------------------------------------------------

    if st.button(
        "Generate Next-Interval Forecast",
        width="stretch",
        key="phase1917_generate_forecast"
    ):
        try:
            forecast_result = engine.predict_next(data)

            st.session_state["latest_forecast"] = {
                "timestamp": forecast_result[
                    "forecast_timestamp"
                ].isoformat(),
                "prediction": float(
                    forecast_result["predicted_usage_kwh"]
                ),
                "features": forecast_result[
                    "features"
                ].iloc[0].to_dict()
            }

            st.success("Forecast generated successfully.")

        except Exception as exc:
            st.error("Forecast generation failed. Please retry or contact support.")

    # --------------------------------------------------------
    # Historical trend and forecast visualization
    # --------------------------------------------------------

    forecast_state = st.session_state.get("latest_forecast")

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=recent["_forecast_time"],
            y=recent["_forecast_usage"],
            mode="lines",
            name="Historical energy",
            line=dict(width=2),
            fill="tozeroy",
            fillcolor="rgba(34, 211, 238, 0.08)"
        )
    )

    if forecast_state:
        forecast_time = pd.Timestamp(
            forecast_state["timestamp"]
        )

        fig.add_trace(
            go.Scatter(
                x=[forecast_time],
                y=[forecast_state["prediction"]],
                mode="markers",
                name="15-minute forecast",
                marker=dict(
                    size=14,
                    symbol="diamond",
                    line=dict(width=2)
                )
            )
        )

    fig.update_layout(
        title="Recent Energy Consumption & Next-Interval Forecast",
        xaxis_title="Timestamp",
        yaxis_title="Energy Consumption (kWh)",
        template="plotly_dark",
        height=430,
        hovermode="x unified",
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=20, r=20, t=75, b=20)
    )

    st.plotly_chart(fig, width="stretch")

    # --------------------------------------------------------
    # Forecast results and professional reports
    # --------------------------------------------------------

    if forecast_state:

        result = forecast_state

        st.subheader("Forecast Result")

        a, b, c = st.columns(3)

        a.metric(
            "Predicted Energy",
            f"{result['prediction']:.2f} kWh"
        )

        b.metric(
            "Forecast Timestamp",
            pd.Timestamp(result["timestamp"]).strftime(
                "%Y-%m-%d %H:%M"
            )
        )

        c.metric(
            "Forecast Horizon",
            "15 minutes"
        )

        st.info(
            "This estimate uses the latest available historical "
            "observations. It is not a live sensor forecast."
        )

        with st.expander("Inspect Model Input Features"):
            st.json(result["features"])

        # ----------------------------------------------------
        # Report data
        # ----------------------------------------------------

        summary = {
            "Forecast Timestamp": result["timestamp"],
            "Predicted Energy (kWh)": result["prediction"],
            "Forecast Horizon": "15 minutes",
            "Model": engine.model_name,
            "Historical Records": len(data),
            "Data End Timestamp": str(
                history["_forecast_time"].max()
            )
        }

        summary_df = pd.DataFrame([summary])

        features_df = pd.DataFrame({
            "Feature": list(result["features"].keys()),
            "Value": list(result["features"].values())
        })

        recent_export = recent[
            ["_forecast_time", "_forecast_usage"]
        ].rename(columns={
            "_forecast_time": "Timestamp",
            "_forecast_usage": "Usage_kWh"
        })

        # ----------------------------------------------------
        # CSV export
        # ----------------------------------------------------

        csv_bytes = summary_df.to_csv(
            index=False
        ).encode("utf-8")

        # ----------------------------------------------------
        # Excel export
        # ----------------------------------------------------

        excel_buffer = BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            summary_df.to_excel(
                writer,
                sheet_name="Forecast Summary",
                index=False
            )

            features_df.to_excel(
                writer,
                sheet_name="Model Features",
                index=False
            )

            recent_export.to_excel(
                writer,
                sheet_name="Recent History",
                index=False
            )

            for sheet in writer.sheets.values():
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions

                for column_cells in sheet.columns:
                    max_length = max(
                        len(str(cell.value or ""))
                        for cell in column_cells
                    )

                    sheet.column_dimensions[
                        column_cells[0].column_letter
                    ].width = min(max_length + 3, 38)

        excel_bytes = excel_buffer.getvalue()

        # ----------------------------------------------------
        # PDF export
        # ----------------------------------------------------

        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle
        )

        pdf_buffer = BytesIO()

        pdf = SimpleDocTemplate(
            pdf_buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=17 * mm,
            bottomMargin=17 * mm
        )

        styles = getSampleStyleSheet()

        styles.add(
            ParagraphStyle(
                name="ReportTitleCustom",
                parent=styles["Title"],
                fontSize=20,
                leading=25,
                textColor=colors.HexColor("#0F766E"),
                alignment=TA_CENTER,
                spaceAfter=12
            )
        )

        story = []

        story.append(
            Paragraph(
                "INDUSTRIAL ENERGY INTELLIGENCE",
                styles["ReportTitleCustom"]
            )
        )

        story.append(
            Paragraph(
                "Forecasting & Predictive Analytics Report",
                styles["Heading2"]
            )
        )

        story.append(Spacer(1, 8))

        story.append(
            Paragraph(
                "Forecast Summary",
                styles["Heading2"]
            )
        )

        summary_table_data = [
            ["Metric", "Value"]
        ] + [
            [str(k), str(v)]
            for k, v in summary.items()
        ]

        summary_table = Table(
            summary_table_data,
            colWidths=[65 * mm, 95 * mm],
            repeatRows=1
        )

        summary_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#123047")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#F1F5F9")]),
                ("PADDING", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
            ])
        )

        story.append(summary_table)
        story.append(Spacer(1, 14))

        metrics = metadata.get("test_metrics", {})

        story.append(
            Paragraph(
                "Validated Model Evaluation",
                styles["Heading2"]
            )
        )

        evaluation_data = [
            ["Metric", "Test Result"],
            ["MAE", f"{float(metrics.get('test_mae', 0)):.4f} kWh"],
            ["RMSE", f"{float(metrics.get('test_rmse', 0)):.4f}"],
            ["R²", f"{float(metrics.get('test_r2', 0)):.4f}"],
            ["WAPE", f"{float(metrics.get('test_wape_percent', 0)):.2f}%"]
        ]

        evaluation_table = Table(
            evaluation_data,
            colWidths=[65 * mm, 95 * mm]
        )

        evaluation_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#123047")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#F1F5F9")]),
                ("PADDING", (0, 0), (-1, -1), 7)
            ])
        )

        story.append(evaluation_table)
        story.append(Spacer(1, 14))

        story.append(
            Paragraph(
                "Model Input Features",
                styles["Heading2"]
            )
        )

        feature_rows = [["Feature", "Value"]]

        for _, row in features_df.iterrows():
            feature_rows.append([
                str(row["Feature"]),
                str(row["Value"])
            ])

        feature_table = Table(
            feature_rows,
            colWidths=[85 * mm, 75 * mm],
            repeatRows=1
        )

        feature_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#123047")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("PADDING", (0, 0), (-1, -1), 5)
            ])
        )

        story.append(feature_table)
        story.append(Spacer(1, 14))

        story.append(
            Paragraph(
                "Important Interpretation",
                styles["Heading2"]
            )
        )

        story.append(
            Paragraph(
                "The forecast is generated from the latest available "
                "historical observations and represents a 15-minute "
                "next-interval estimate. It is not a live sensor reading. "
                "Model evaluation metrics represent the chronological "
                "holdout test results and are not a guarantee of future "
                "forecast accuracy.",
                styles["BodyText"]
            )
        )

        pdf.build(story)
        pdf_bytes = pdf_buffer.getvalue()

        # ----------------------------------------------------
        # Download controls
        # ----------------------------------------------------

        st.subheader("Professional Report Exports")

        x, y, z = st.columns(3)

        x.download_button(
            "Download Forecast CSV",
            data=csv_bytes,
            file_name="industrial_energy_forecast.csv",
            mime="text/csv",
            width="stretch",
            key="phase1917_csv"
        )

        y.download_button(
            "Download Excel Report",
            data=excel_bytes,
            file_name="industrial_energy_forecast_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key="phase1917_excel"
        )

        z.download_button(
            "Download PDF Report",
            data=pdf_bytes,
            file_name="industrial_energy_forecast_report.pdf",
            mime="application/pdf",
            width="stretch",
            key="phase1917_pdf"
        )

    else:
        st.info(
            "Generate a forecast to unlock the prediction summary "
            "and professional report downloads."
        )

    # --------------------------------------------------------
    # Existing validated model metrics
    # --------------------------------------------------------

    metrics = metadata.get("test_metrics", {})

    section(
        "Validated Model Evaluation",
        "Chronological holdout test results; the test set was not "
        "used for model selection."
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "MAE",
        f"{float(metrics.get('test_mae', 0)):.3f} kWh"
    )

    b.metric(
        "RMSE",
        f"{float(metrics.get('test_rmse', 0)):.3f} kWh"
    )

    c.metric(
        "R²",
        f"{float(metrics.get('test_r2', 0)):.4f}"
    )

    d.metric(
        "WAPE",
        f"{float(metrics.get('test_wape_percent', 0)):.2f}%"
    )


# ============================================================
# REMAINING MODULES — NEXT DEVELOPMENT PHASE
# ============================================================


elif page == "Anomaly Intelligence":

    section(
        "Anomaly Intelligence",
        "Historical screening of unusual energy and electrical operating patterns."
    )

    from sklearn.ensemble import IsolationForest

    anomaly_features = [
        "Usage_kWh",
        "Lagging_Current_Reactive.Power_kVarh",
        "Leading_Current_Reactive_Power_kVarh",
        "Lagging_Current_Power_Factor",
        "Leading_Current_Power_Factor",
        "CO2(tCO2)"
    ]

    @st.cache_data(show_spinner="Screening historical operating intervals...")
    def calculate_anomalies(frame):
        values = frame[anomaly_features].astype(float).copy()

        detector = IsolationForest(
            n_estimators=250,
            contamination=0.01,
            random_state=42,
            n_jobs=-1
        )

        detector.fit(values)

        result = frame[
            ["timestamp"] + anomaly_features
        ].copy()

        result["anomaly_score"] = detector.decision_function(values)
        result["is_anomaly"] = detector.predict(values) == -1

        return result

    try:
        anomalies = calculate_anomalies(data)
        flagged = anomalies[anomalies["is_anomaly"]].copy()
        normal = anomalies[~anomalies["is_anomaly"]]

        a, b, c, d = st.columns(4)

        a.metric("Intervals screened", f"{len(anomalies):,}")
        b.metric("Flagged candidates", f"{len(flagged):,}")
        c.metric(
            "Flag rate",
            f"{len(flagged) / len(anomalies) * 100:.2f}%"
        )
        d.metric(
            "Mean flagged energy",
            f"{flagged['Usage_kWh'].mean():.2f} kWh"
            if len(flagged) else "N/A"
        )

        section(
            "Normal vs flagged behaviour",
            "Differences are descriptive; an anomaly flag is not proof of a fault."
        )

        comparison = pd.DataFrame({
            "Group": ["Normal", "Flagged"],
            "Average energy (kWh)": [
                normal["Usage_kWh"].mean(),
                flagged["Usage_kWh"].mean()
            ],
            "Average lagging reactive (kVArh)": [
                normal["Lagging_Current_Reactive.Power_kVarh"].mean(),
                flagged["Lagging_Current_Reactive.Power_kVarh"].mean()
            ],
            "Average lagging PF": [
                normal["Lagging_Current_Power_Factor"].mean(),
                flagged["Lagging_Current_Power_Factor"].mean()
            ]
        })

        st.dataframe(
            comparison.round(3),
            width="stretch",
            hide_index=True
        )

        left, right = st.columns(2)

        with left:
            fig = px.histogram(
                anomalies,
                x="Usage_kWh",
                color="is_anomaly",
                nbins=55,
                barmode="overlay",
                opacity=0.72,
                color_discrete_map={
                    False: "#5685FF",
                    True: "#FFBD66"
                },
                labels={
                    "Usage_kWh": "Interval energy (kWh)",
                    "is_anomaly": "Flagged"
                },
                title="Energy distribution: normal vs flagged"
            )
            st.plotly_chart(
                style_figure(fig, 340),
                width="stretch"
            )

        with right:
            monthly_flags = (
                anomalies.assign(
                    month=anomalies["timestamp"].dt.strftime("%b"),
                    month_number=anomalies["timestamp"].dt.month
                )
                .groupby(["month_number", "month"], as_index=False)
                .agg(
                    flagged=("is_anomaly", "sum"),
                    total=("is_anomaly", "size")
                )
                .sort_values("month_number")
            )

            monthly_flags["flag_rate_pct"] = (
                monthly_flags["flagged"] /
                monthly_flags["total"] * 100
            )

            fig = px.bar(
                monthly_flags,
                x="month",
                y="flag_rate_pct",
                title="Monthly flagged interval rate",
                labels={
                    "month": "Month",
                    "flag_rate_pct": "Flagged intervals (%)"
                },
                color_discrete_sequence=["#9B7BFF"]
            )

            st.plotly_chart(
                style_figure(fig, 340, False),
                width="stretch"
            )

        section("Flagged interval register")

        flagged["timestamp"] = flagged["timestamp"].astype(str)

        st.dataframe(
            flagged.sort_values("anomaly_score").head(100),
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download flagged intervals CSV",
            flagged.to_csv(index=False).encode("utf-8"),
            file_name="industrial_energy_anomaly_candidates.csv",
            mime="text/csv",
            width="stretch"
        )

        st.warning(
            "This application screening model uses a 1% contamination "
            "assumption and is fitted on the historical dataset. "
            "Flags are inspection candidates, not confirmed equipment faults."
        )

    except Exception as exc:
        st.error("Anomaly analysis failed. Please retry or contact support.")

elif page == "Peak Demand":

    section(
        "Peak Demand Intelligence",
        "Identify high-demand intervals and understand when demand concentrates."
    )

    threshold = float(data["Usage_kWh"].quantile(0.95))
    peak_data = data.copy()
    peak_data["is_high_demand"] = (
        peak_data["Usage_kWh"] >= threshold
    )

    high = peak_data[peak_data["is_high_demand"]]
    avg = float(data["Usage_kWh"].mean())
    maximum = float(data["Usage_kWh"].max())

    a, b, c, d = st.columns(4)

    a.metric("Average interval energy", f"{avg:.2f} kWh")
    b.metric("Maximum interval energy", f"{maximum:.2f} kWh")
    c.metric("95th percentile threshold", f"{threshold:.2f} kWh")
    d.metric("High-demand intervals", f"{len(high):,}")

    st.caption(
        "Equivalent average power is calculated by multiplying "
        "15-minute interval energy by four."
    )

    left, right = st.columns(2)

    with left:
        hourly = (
            data.assign(hour=data["timestamp"].dt.hour)
            .groupby("hour", as_index=False)
            .agg(
                average_energy=("Usage_kWh", "mean"),
                maximum_energy=("Usage_kWh", "max")
            )
        )

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=hourly["hour"],
            y=hourly["average_energy"],
            mode="lines+markers",
            name="Average",
            line=dict(color="#29D3E2", width=3)
        ))

        fig.add_trace(go.Scatter(
            x=hourly["hour"],
            y=hourly["maximum_energy"],
            mode="lines",
            name="Maximum",
            line=dict(color="#FFBD66", dash="dot", width=2)
        ))

        fig.update_layout(
            title="Hourly demand profile",
            xaxis_title="Hour of day",
            yaxis_title="Interval energy (kWh)"
        )

        st.plotly_chart(
            style_figure(fig, 350),
            width="stretch"
        )

    with right:
        monthly = (
            peak_data.assign(
                month=peak_data["timestamp"].dt.strftime("%b"),
                month_num=peak_data["timestamp"].dt.month
            )
            .groupby(["month_num", "month"], as_index=False)
            .agg(
                average_energy=("Usage_kWh", "mean"),
                high_demand_count=("is_high_demand", "sum")
            )
            .sort_values("month_num")
        )

        fig = px.bar(
            monthly,
            x="month",
            y="high_demand_count",
            title="High-demand intervals by month",
            labels={
                "month": "Month",
                "high_demand_count": "High-demand intervals"
            },
            color_discrete_sequence=["#5685FF"]
        )

        st.plotly_chart(
            style_figure(fig, 350, False),
            width="stretch"
        )

    section("Highest recorded demand intervals")

    top = peak_data.nlargest(25, "Usage_kWh")[
        ["timestamp", "Usage_kWh", "interval_power_kw", "Load_Type"]
    ].copy()

    top["timestamp"] = top["timestamp"].astype(str)

    st.dataframe(
        top,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download high-demand intervals CSV",
        high.to_csv(index=False).encode("utf-8"),
        file_name="industrial_high_demand_intervals.csv",
        mime="text/csv",
        width="stretch"
    )

    st.info(
        "The 95th percentile is a relative historical screening threshold. "
        "No site tariff, contracted capacity or demand-charge data is "
        "available, so financial savings are not calculated."
    )

elif page == "Power Quality":

    section(
        "Power Quality Intelligence",
        "Review power-factor and reactive-energy behaviour across load conditions."
    )

    pf = data.copy()

    lag_pf = "Lagging_Current_Power_Factor"
    lead_pf = "Leading_Current_Power_Factor"
    lag_reactive = "Lagging_Current_Reactive.Power_kVarh"
    lead_reactive = "Leading_Current_Reactive_Power_kVarh"

    avg_lag_pf = float(pf[lag_pf].mean())
    avg_lead_pf = float(pf[lead_pf].mean())
    avg_lag_reactive = float(pf[lag_reactive].mean())
    avg_lead_reactive = float(pf[lead_reactive].mean())

    a, b, c, d = st.columns(4)

    a.metric("Average lagging PF", f"{avg_lag_pf:.2f}")
    b.metric("Average leading PF", f"{avg_lead_pf:.2f}")
    c.metric("Lagging reactive mean", f"{avg_lag_reactive:.2f} kVArh")
    d.metric("Leading reactive mean", f"{avg_lead_reactive:.2f} kVArh")

    left, right = st.columns(2)

    with left:
        fig = go.Figure()

        fig.add_trace(go.Histogram(
            x=pf[lag_pf],
            name="Lagging PF",
            opacity=.72,
            marker_color="#29D3E2",
            nbinsx=35
        ))

        fig.add_trace(go.Histogram(
            x=pf[lead_pf],
            name="Leading PF",
            opacity=.58,
            marker_color="#9B7BFF",
            nbinsx=35
        ))

        fig.update_layout(
            title="Power factor distributions",
            xaxis_title="Power factor",
            yaxis_title="Intervals",
            barmode="overlay"
        )

        st.plotly_chart(
            style_figure(fig, 350),
            width="stretch"
        )

    with right:
        fig = px.scatter(
            pf.sample(min(2500, len(pf)), random_state=42),
            x="Usage_kWh",
            y=lag_reactive,
            color=lag_pf,
            color_continuous_scale="Viridis",
            labels={
                "Usage_kWh": "Interval energy (kWh)",
                lag_reactive: "Lagging reactive energy (kVArh)",
                lag_pf: "Lagging power factor"
            },
            title="Energy vs lagging reactive energy"
        )

        st.plotly_chart(
            style_figure(fig, 350, False),
            width="stretch"
        )

    section("Lagging power-factor distribution")

    bins = [0, 60, 70, 80, 90, 100.000001]
    labels = ["0–60", "60–70", "70–80", "80–90", "90–100"]

    pf["PF band"] = pd.cut(
        pf[lag_pf],
        bins=bins,
        labels=labels,
        include_lowest=True,
        right=False
    )

    bands = (
        pf.groupby("PF band", observed=False)
        .size()
        .reset_index(name="intervals")
    )

    bands["percentage"] = (
        bands["intervals"] / len(pf) * 100
    )

    fig = px.bar(
        bands,
        x="PF band",
        y="percentage",
        text="intervals",
        title="Lagging power-factor bands",
        labels={
            "PF band": "Power factor band",
            "percentage": "Share of intervals (%)"
        },
        color_discrete_sequence=["#5685FF"]
    )

    st.plotly_chart(
        style_figure(fig, 310, False),
        width="stretch"
    )

    st.dataframe(
        bands.round(2),
        width="stretch",
        hide_index=True
    )

    st.warning(
        "Power-factor interpretation depends on operating load, site standards "
        "and electrical-system design. These descriptive bands are not "
        "compliance limits and do not establish a compensation requirement."
    )

elif page == "Carbon Intelligence":

    section(
        "Carbon Intelligence",
        "Explore recorded CO₂ values and their relationship with energy use."
    )

    total_co2 = float(data["CO2(tCO2)"].sum())
    mean_co2 = float(data["CO2(tCO2)"].mean())
    median_co2 = float(data["CO2(tCO2)"].median())
    correlation = float(
        data["Usage_kWh"].corr(data["CO2(tCO2)"])
    )

    a, b, c, d = st.columns(4)

    a.metric("Recorded CO₂ sum", f"{total_co2:.3f}")
    b.metric("Average interval CO₂", f"{mean_co2:.5f}")
    c.metric("Median interval CO₂", f"{median_co2:.5f}")
    d.metric("Energy–CO₂ correlation", f"{correlation:.4f}")

    monthly = (
        data.assign(
            month=data["timestamp"].dt.strftime("%b"),
            month_num=data["timestamp"].dt.month
        )
        .groupby(["month_num", "month"], as_index=False)
        .agg(
            co2_total=("CO2(tCO2)", "sum"),
            energy_total=("Usage_kWh", "sum")
        )
        .sort_values("month_num")
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            monthly,
            x="month",
            y="co2_total",
            title="Monthly recorded CO₂",
            labels={
                "month": "Month",
                "co2_total": "Recorded CO₂ sum"
            },
            color_discrete_sequence=["#38D9A9"]
        )

        st.plotly_chart(
            style_figure(fig, 350, False),
            width="stretch"
        )

    with right:
        # Dependency-free OLS trendline using pandas calculations.
        # This avoids Plotly Express importing statsmodels.
        carbon_sample = data.sample(
            min(2500, len(data)),
            random_state=42
        )

        fig = px.scatter(
            carbon_sample,
            x="Usage_kWh",
            y="CO2(tCO2)",
            opacity=.55,
            color_discrete_sequence=["#29D3E2"],
            labels={
                "Usage_kWh": "Interval energy (kWh)",
                "CO2(tCO2)": "Recorded CO₂"
            },
            title="Energy vs recorded CO₂"
        )

        sample_x = carbon_sample["Usage_kWh"].astype(float)
        sample_y = carbon_sample["CO2(tCO2)"].astype(float)

        variance_x = float(sample_x.var())

        if len(carbon_sample) >= 2 and variance_x > 0:
            slope = float(sample_x.cov(sample_y) / variance_x)
            intercept = float(sample_y.mean() - slope * sample_x.mean())

            x_min = float(sample_x.min())
            x_max = float(sample_x.max())

            fig.add_scatter(
                x=[x_min, x_max],
                y=[
                    slope * x_min + intercept,
                    slope * x_max + intercept
                ],
                mode="lines",
                name="OLS trendline",
                line={
                    "color": "#F59E0B",
                    "width": 2
                }
            )

        st.plotly_chart(
            style_figure(fig, 350, False),
            width="stretch"
        )

    section("Monthly carbon and energy register")

    st.dataframe(
        monthly.rename(columns={
            "month": "Month",
            "co2_total": "Recorded CO₂ sum",
            "energy_total": "Recorded energy (kWh)"
        }).round(3),
        width="stretch",
        hide_index=True
    )

    st.info(
        "The CO₂ values are taken directly from the source dataset. "
        "They are not independently verified emissions measurements. "
        "No live emissions factor or external grid-intensity feed is connected."
    )


elif page == "Operations Command Center":

    section(
        "Operations Command Center",
        "Historical telemetry replay, operational screening, event management "
        "and engineering recommendations."
    )

    st.warning(
        "HISTORICAL DEMO MODE — This workspace replays the supplied 2018 "
        "dataset. It is not connected to live plant sensors, PLCs, SCADA "
        "or industrial control systems. Screening results are advisory, "
        "not confirmed equipment faults."
    )

    # -------------------------------------------------------------------------
    # SESSION INITIALIZATION
    # -------------------------------------------------------------------------

    try:
        # ---------------------------------------------------------------------
        # CONTROLLED OPERATIONAL ALERT BACKEND
        # JSON remains the default. PostgreSQL requires explicit opt-in.
        # ---------------------------------------------------------------------

        import os
        from sqlalchemy import text as sqlalchemy_text
        from sqlalchemy.engine import make_url

        from services.database.session import (
            create_database_engine,
            create_session_factory,
        )
        from services.database.alert_repository import (
            PostgresAlertRepository,
        )

        # Read settings without displaying secret values.
        try:
            _streamlit_secrets = st.secrets
        except Exception:
            _streamlit_secrets = {}

        def _read_operations_setting(key, default=""):
            value = os.environ.get(key)

            if value is None or not str(value).strip():
                try:
                    value = _streamlit_secrets.get(key, default)
                except Exception:
                    value = default

            if value is None:
                return default

            return str(value).strip()

        selected_backend = _read_operations_setting(
            "OPERATIONS_ALERT_BACKEND",
            "JSON"
        ).upper()

        if selected_backend not in ("JSON", "POSTGRESQL"):
            raise RuntimeError(
                "OPERATIONS_ALERT_BACKEND must be JSON or POSTGRESQL."
            )

        # Prevent changing backend underneath an already-created session.
        if "operations_workflow" in st.session_state:
            existing_workflow = st.session_state["operations_workflow"]

            active_backend = st.session_state.get(
                "operations_backend_mode"
            )

            if active_backend is None:
                inferred_backend = str(
                    getattr(existing_workflow, "alert_backend", "")
                ).upper()

                if inferred_backend in ("JSON", "POSTGRESQL"):
                    active_backend = inferred_backend

            if active_backend != selected_backend:
                raise RuntimeError(
                    "Operational backend configuration changed during "
                    "an active Streamlit session. Restart the session "
                    "before switching between JSON and PostgreSQL."
                )

            st.session_state["operations_backend_mode"] = active_backend

        # Create the workflow only once per Streamlit session.
        if "operations_workflow" not in st.session_state:

            if selected_backend == "JSON":

                operational_storage = (
                    ROOT / "data" / "operational_events.json"
                )

                workflow = OperationalWorkflow(
                    history=data[REQUIRED].copy(),
                    alert_storage_path=operational_storage,
                    pf_warning_threshold=85.0,
                    pf_critical_threshold=75.0,
                    window_size=96
                )

            else:
                # PostgreSQL mode: fail closed. Never silently fall back
                # to JSON if the database is unavailable or misconfigured.

                engine = None

                try:
                    from services.database.config import get_database_url

                    raw_database_url = _read_operations_setting(
                        "DATABASE_URL",
                        ""
                    )

                    if raw_database_url:
                        database_url = make_url(raw_database_url)

                        if database_url.drivername in (
                            "postgres",
                            "postgresql",
                        ):
                            database_url = database_url.set(
                                drivername="postgresql+psycopg"
                            )

                        if database_url.drivername not in (
                            "postgresql+psycopg",
                            "postgresql+psycopg2",
                        ):
                            raise RuntimeError(
                                "DATABASE_URL must use PostgreSQL."
                            )

                        if not database_url.host or not database_url.database:
                            raise RuntimeError(
                                "DATABASE_URL is incomplete."
                            )
                    else:
                        # Supports environment-based PG* configuration.
                        database_url = get_database_url()

                    if database_url is None:
                        raise RuntimeError(
                            "PostgreSQL connection settings are incomplete."
                        )

                    # Cache identity includes a one-way fingerprint.
                    # The actual URL is excluded from Streamlit's cache key.
                    database_url_string = database_url.render_as_string(
                        hide_password=False
                    )

                    database_url_fingerprint = hashlib.sha256(
                        database_url_string.encode("utf-8")
                    ).hexdigest()

                    engine = get_shared_operations_database_engine(
                        database_url_fingerprint,
                        database_url_string
                    )

                    # Explicit connection check before enabling the workflow.
                    with engine.connect() as connection:
                        result = connection.execute(
                            sqlalchemy_text("SELECT 1")
                        ).scalar_one()

                        if result != 1:
                            raise RuntimeError(
                                "PostgreSQL connectivity check returned "
                                "an unexpected result."
                            )

                    # Factory and workflow are intentionally session-specific.
                    session_factory = create_session_factory(engine)

                    repository = PostgresAlertRepository(
                        session_factory
                    )

                    workflow = OperationalWorkflow(
                        history=data[REQUIRED].copy(),
                        alert_storage_path=None,
                        pf_warning_threshold=85.0,
                        pf_critical_threshold=75.0,
                        window_size=96,
                        alert_repository=repository,
                    )

                except Exception as exc:
                    # Do not dispose a process-shared cached engine here.
                    # Other active Streamlit sessions may be using it.
                    raise RuntimeError(
                        "PostgreSQL backend initialization failed. "
                        "The application has NOT switched to JSON. "
                        "Verify deployment dependencies, DATABASE_URL "
                        "and database availability. "
                        f"Cause: {type(exc).__name__}: {exc}"
                    ) from exc

                # Retain engine/session factory for this Streamlit session.
                st.session_state["operations_database_engine"] = engine
                st.session_state["operations_session_factory"] = (
                    session_factory
                )

            st.session_state["operations_workflow"] = workflow
            st.session_state["operations_backend_mode"] = selected_backend

            st.session_state["operations_cursor"] = min(
                100, len(data) - 1
            )

            st.session_state["operations_latest_result"] = None

        workflow = st.session_state["operations_workflow"]

        # Confirm that the workflow is consistent with the selected backend.
        if st.session_state.get("operations_backend_mode") != selected_backend:
            raise RuntimeError(
                "Operational workflow backend does not match configuration."
            )

        if selected_backend == "POSTGRESQL":
            if "operations_database_engine" not in st.session_state:
                raise RuntimeError(
                    "PostgreSQL engine is missing from the active session."
                )

        # Preserve the existing quality-gated runner initialization below.

        workflow = st.session_state["operations_workflow"]

        # ---------------------------------------------------------------------
        # QUALITY-GATED OPERATIONS RUNNER
        # Historical telemetry is quality-checked before workflow processing.
        # ---------------------------------------------------------------------

        if "operations_runner" not in st.session_state:
            st.session_state["operations_runner"] = QualityGatedOperationsRunner(
                history=data[REQUIRED].copy(),
                workflow=workflow,
                window_size=96
            )

        runner = st.session_state["operations_runner"]

        def run_quality_gated_cycle(cursor):
            gateway_response = runner.process_cursor(cursor)

            if not isinstance(gateway_response, dict):
                raise RuntimeError(
                    "Operations gateway returned an invalid response."
                )

            if gateway_response.get("status") != "PROCESSED":
                reason = gateway_response.get(
                    "reason",
                    "Telemetry quality gate did not authorize processing."
                )
                raise RuntimeError(
                    f"Quality-gated screening blocked: {reason}"
                )

            if gateway_response.get("workflow_invoked") is not True:
                raise RuntimeError(
                    "Gateway did not confirm workflow invocation."
                )

            workflow_result = gateway_response.get("result")

            if not isinstance(workflow_result, dict):
                raise RuntimeError(
                    "Gateway did not return a valid workflow result."
                )

            # Preserve the original workflow result contract for existing UI.
            workflow_result = dict(workflow_result)

            # Attach quality evidence without changing existing result fields.
            workflow_result["quality_gate"] = gateway_response.get(
                "quality_gate", {}
            )
            workflow_result["integration_metadata"] = {
                "gateway_status": gateway_response.get("status"),
                "workflow_invoked": gateway_response.get("workflow_invoked"),
                "gateway_version": gateway_response.get("gateway_version"),
                "cleanup_attempted": gateway_response.get(
                    "cleanup_attempted", False
                ),
                "cleanup_status": gateway_response.get(
                    "cleanup_status", "NOT_REPORTED"
                ),
                "cleanup_error": gateway_response.get("cleanup_error"),
                "source_mode": "HISTORICAL_REPLAY_DEMO",
                "is_live": False,
                "is_simulated": True
            }

            return workflow_result

    except Exception as exc:
        st.error("Operations workflow initialization failed. Please contact support.")
        st.stop()

    # -------------------------------------------------------------------------
    # REPLAY CONTROLS
    # -------------------------------------------------------------------------

    section(
        "Historical Telemetry Replay",
        "Select a historical observation and run the operational screening "
        "workflow against its preceding 96 records."
    )

    current_cursor = int(
        st.session_state.get("operations_cursor", 100)
    )

    control_left, control_middle, control_right = st.columns([2, 1, 2])

    with control_left:
        selected_cursor = st.number_input(
            "Historical record cursor",
            min_value=0,
            max_value=len(data) - 1,
            value=min(current_cursor, len(data) - 1),
            step=1
        )

    with control_middle:
        replay_step = st.number_input(
            "Advance by records",
            min_value=1,
            max_value=96,
            value=1,
            step=1
        )

    with control_right:
        loop_replay = st.checkbox(
            "Loop replay at end of dataset",
            value=False
        )

    selected_cursor = int(selected_cursor)
    replay_step = int(replay_step)

    action_left, action_right = st.columns(2)

    with action_left:
        run_selected = st.button(
            "Run Screening at Selected Record",
            width="stretch"
        )

    with action_right:
        advance_and_run = st.button(
            "Advance & Run Next Cycle",
            width="stretch"
        )

    if run_selected:
        try:
            result = run_quality_gated_cycle(selected_cursor)

            st.session_state["operations_cursor"] = selected_cursor
            st.session_state["operations_latest_result"] = result

            st.success("Historical screening cycle completed.")

        except Exception as exc:
            cleanup_metadata = getattr(exc, "cleanup_metadata", None)
            if isinstance(cleanup_metadata, dict):
                cleanup_status = cleanup_metadata.get(
                    "cleanup_status", "NOT_REPORTED"
                )
                if cleanup_status == "FAILED":
                    st.warning(
                        "Telemetry cleanup encountered an issue. "
                        "Please contact support."
                    )
                elif cleanup_status == "SUCCEEDED":
                    st.caption("Telemetry source cleanup completed.")
                elif cleanup_status == "NOT_ATTEMPTED":
                    st.caption("Telemetry source cleanup was not attempted.")
            st.error("Screening cycle failed. Please retry or contact support.")

    if advance_and_run:
        try:
            next_cursor = workflow.advance(
                selected_cursor,
                step=replay_step,
                loop=loop_replay
            )

            result = run_quality_gated_cycle(next_cursor)

            st.session_state["operations_cursor"] = next_cursor
            st.session_state["operations_latest_result"] = result

            st.success("Replay advanced and screening cycle completed.")

        except Exception as exc:
            cleanup_metadata = getattr(exc, "cleanup_metadata", None)
            if isinstance(cleanup_metadata, dict):
                cleanup_status = cleanup_metadata.get(
                    "cleanup_status", "NOT_REPORTED"
                )
                if cleanup_status == "FAILED":
                    st.warning(
                        "Telemetry cleanup encountered an issue. "
                        "Please contact support."
                    )
                elif cleanup_status == "SUCCEEDED":
                    st.caption("Telemetry source cleanup completed.")
                elif cleanup_status == "NOT_ATTEMPTED":
                    st.caption("Telemetry source cleanup was not attempted.")
            st.error("Replay advancement failed. Please retry or contact support.")

    latest = st.session_state.get("operations_latest_result")

    # -------------------------------------------------------------------------
    # LATEST OBSERVATION
    # -------------------------------------------------------------------------

    if latest is not None:

        snapshot = latest["snapshot"]
        screening = latest["screening"]

        section("Current Operational Observation")

        st.caption(
            f"Source: {snapshot['source_mode']} | "
            f"Observation: {snapshot['timestamp']} | "
            f"Cursor: {snapshot['cursor']} | "
            f"Interval: {snapshot['measurement_interval']}"
        )

        k1, k2, k3, k4 = st.columns(4)

        k1.metric(
            "Energy Consumption",
            f"{snapshot['energy_kwh']:.2f} kWh"
        )

        k2.metric(
            "Equivalent Average Power",
            f"{snapshot['equivalent_average_power_kw']:.2f} kW"
        )

        k3.metric(
            "Lagging Power Factor",
            f"{snapshot['lagging_power_factor']:.2f}%"
        )

        k4.metric(
            "Operational Screening",
            screening["status"]
        )

        s1, s2, s3 = st.columns(3)

        s1.metric("Screening Alerts", screening["alert_count"])
        s2.metric("Critical Observations", screening["critical_count"])
        s3.metric("Warnings", screening["warning_count"])

        # Historical window chart
        cursor = int(snapshot["cursor"])
        start = max(0, cursor - 95)

        replay_chart_data = data.iloc[start:cursor + 1].copy()

        section("Historical Energy Behaviour")

        if not replay_chart_data.empty:

            fig = px.line(
                replay_chart_data,
                x="timestamp",
                y="Usage_kWh",
                title="Energy consumption — preceding replay window"
            )

            fig.update_traces(
                line=dict(color="#29D3E2", width=2)
            )

            st.plotly_chart(
                style_figure(fig, 340, False),
                width="stretch"
            )

        # Screening alert details
        section("Screening Findings")

        if screening["alerts"]:

            alert_frame = pd.DataFrame(screening["alerts"])

            st.dataframe(
                alert_frame,
                width="stretch",
                hide_index=True
            )

        else:
            st.success(
                "No threshold breach was identified in this observation. "
                "This does not establish that the equipment is fault-free."
            )

        with st.expander("Screening configuration and limitations"):
            configuration = screening.get(
                "screening_configuration", {}
            ) or {}

            if isinstance(configuration, dict) and configuration:
                configuration_rows = []

                for config_key, config_value in configuration.items():
                    readable_key = str(config_key).replace(
                        "_", " "
                    ).title()

                    if isinstance(config_value, (int, float)):
                        readable_value = f"{config_value:g}"
                        if "percent" in str(config_key).lower():
                            readable_value += "%"
                    else:
                        readable_value = str(config_value)

                    configuration_rows.append({
                        "Configuration": readable_key,
                        "Value": readable_value
                    })

                st.dataframe(
                    pd.DataFrame(configuration_rows),
                    width="stretch",
                    hide_index=True
                )
            else:
                st.caption("No screening configuration is available.")

            st.markdown("**Screening limitations**")
            for limitation in screening.get("limitations", []):
                st.write("•", limitation)

    else:
        st.info(
            "No replay cycle has been run in this session. "
            "Select a record and click Run Screening to begin."
        )

    # -------------------------------------------------------------------------
    # EVENT MANAGEMENT
    # -------------------------------------------------------------------------

    section(
        "Alert & Event Management",
        "Track operational observations through a controlled event lifecycle."
    )

    try:
        event_summary = workflow.get_summary()

        e1, e2, e3, e4 = st.columns(4)

        e1.metric(
            "Total Events",
            event_summary["total_events"]
        )

        e2.metric(
            "New Events",
            event_summary["status_counts"]["NEW"]
        )

        e3.metric(
            "Acknowledged",
            event_summary["status_counts"]["ACKNOWLEDGED"]
        )

        e4.metric(
            "Unresolved Critical",
            event_summary["critical_unresolved"]
        )

        events = workflow.get_events(
            status=None,
            severity=None,
            limit=200
        )

        if events:

            event_display = []

            for event in events:
                event_display.append({
                    "Event ID": event.get("event_id"),
                    "Observed At": event.get("observed_at"),
                    "Alert": event.get("title"),
                    "Severity": event.get("severity"),
                    "Status": event.get("status"),
                    "Metric": event.get("metric"),
                    "Source": event.get("source_mode")
                })

            st.dataframe(
                pd.DataFrame(event_display),
                width="stretch",
                hide_index=True
            )

            event_ids = [
                event["event_id"] for event in events
            ]

            selected_event_id = st.selectbox(
                "Select an event for review",
                options=event_ids,
                format_func=lambda event_id: (
                    next(
                        (
                            f"{event.get('title')} | "
                            f"{event.get('severity')} | "
                            f"{event.get('status')} | "
                            f"{event_id[:8]}"
                            for event in events
                            if event["event_id"] == event_id
                        ),
                        event_id
                    )
                )
            )

            selected_event = next(
                event for event in events
                if event["event_id"] == selected_event_id
            )

            # State-aware controls prevent invalid repeated actions.
            selected_event_status = str(
                selected_event.get("status", "")
            ).upper()

            with st.expander("Selected event evidence and audit history"):
                st.write("**Evidence:**", selected_event.get("evidence"))
                st.write(
                    "**Recommended response:**",
                    selected_event.get("recommendation")
                )
                st.write("**Observed at:**", selected_event.get("observed_at"))
                st.write("**Event history:**")

                history_entries = selected_event.get("history") or []

                if isinstance(history_entries, dict):
                    history_entries = [history_entries]

                if isinstance(history_entries, list) and history_entries:
                    for history_index, history_item in enumerate(history_entries):

                        if not isinstance(history_item, dict):
                            continue

                        history_action = str(
                            history_item.get("action", "EVENT")
                        ).replace("_", " ").title()

                        history_actor = str(
                            history_item.get("actor", "SYSTEM")
                        )

                        history_time = history_item.get("at", "Timestamp unavailable")
                        history_note = str(
                            history_item.get("note", "No additional details.")
                        )

                        try:
                            parsed_time = datetime.fromisoformat(
                                str(history_time).replace("Z", "+00:00")
                            )
                            formatted_time = parsed_time.strftime(
                                "%d %b %Y, %I:%M:%S %p UTC"
                            )
                        except (ValueError, TypeError):
                            formatted_time = str(history_time)

                        with st.container(border=True):
                            event_col, detail_col = st.columns([1, 4])

                            with event_col:
                                st.markdown(f"**{history_action}**")

                            with detail_col:
                                st.caption(
                                    f"{formatted_time}  ·  {history_actor}"
                                )
                                st.write(history_note)

                else:
                    st.caption("No event history is available for this record.")

            event_action_left, event_action_right = st.columns(2)

            with event_action_left:

                operator = st.text_input(
                    "Operator / reviewer",
                    value="MVP_OPERATOR"
                )

                acknowledgement_note = st.text_input(
                    "Acknowledgement note",
                    value="Reviewed in historical demo workspace."
                )

                if st.button(
                    "Acknowledge Selected Event",
                    width="stretch",
                    disabled=(selected_event_status != "NEW")
                ):

                    try:
                        workflow.acknowledge_event(
                            selected_event_id,
                            actor=operator.strip() or "MVP_OPERATOR",
                            note=acknowledgement_note
                        )

                        st.success("Event acknowledged.")
                        st.rerun()

                    except Exception as exc:
                        st.error("The event could not be acknowledged. Please retry or contact support.")

            with event_action_right:

                resolution_note = st.text_area(
                    "Resolution explanation",
                    placeholder=(
                        "Describe the review performed and why this "
                        "event can be marked resolved."
                    ),
                    height=100
                )

                if st.button(
                    "Resolve Selected Event",
                    width="stretch",
                    disabled=(selected_event_status == "RESOLVED")
                ):

                    try:
                        if not resolution_note.strip():
                            st.error(
                                "A resolution explanation is required."
                            )
                        else:
                            workflow.resolve_event(
                                selected_event_id,
                                actor=operator.strip() or "MVP_OPERATOR",
                                resolution_note=resolution_note.strip()
                            )

                            st.success("Event resolved and audit history updated.")
                            st.rerun()

                    except Exception as exc:
                        st.error("The event could not be resolved. Please retry or contact support.")

        else:
            st.info(
                "No events have been generated yet. "
                "Run a historical screening cycle to create events."
            )

    except Exception as exc:
        st.error("Event management could not be loaded. Please retry or contact support.")

    # -------------------------------------------------------------------------
    # ENGINEERING RECOMMENDATIONS
    # -------------------------------------------------------------------------

    section(
        "Engineering Recommendation Engine",
        "Evidence-linked advisory actions for qualified human review."
    )

    if latest is not None:

        recommendations = latest.get("recommendations", [])

        if recommendations:

            for recommendation in recommendations:

                priority = recommendation.get("priority", "INFO")
                title = recommendation.get("title", "Engineering recommendation")

                with st.expander(
                    f"{priority} — {title}",
                    expanded=True
                ):

                    st.write("**Recommendation status:**",
                             recommendation.get("status"))

                    st.write("**Trigger:**",
                             recommendation.get("trigger"))

                    st.write("**Evidence:**")
                    st.json(recommendation.get("evidence", {}))

                    st.write("**Recommended engineering actions:**")

                    for action in recommendation.get(
                        "recommended_actions", []
                    ):
                        st.write("•", action)

                    st.write("**Verification steps:**")

                    for step in recommendation.get(
                        "verification_steps", []
                    ):
                        st.write("•", step)

                    st.write(
                        "**Expected operational benefit:**",
                        recommendation.get("expected_operational_benefit")
                    )

                    st.caption(
                        "Related event IDs: "
                        + ", ".join(
                            recommendation.get("related_event_ids", [])
                        )
                    )

        else:
            st.info(
                "No engineering recommendations were generated "
                "for the selected observation."
            )

    else:
        st.info(
            "Recommendations will appear after the first screening cycle."
        )

    # -------------------------------------------------------------------------
    # DATA GOVERNANCE / LIMITATIONS
    # -------------------------------------------------------------------------

    section("Operational Data Governance")

    st.markdown(
        """
        - **Data source:** Supplied historical industrial energy dataset.
        - **Replay mode:** Historical demonstration, not live telemetry.
        - **Alert classification:** Threshold-based operational screening.
        - **Event persistence:** Local JSON event store.
        - **Human review:** Required before acting on recommendations.
        - **Equipment control:** Disabled.
        - **Production integration:** PLC, SCADA, OPC-UA and MQTT connections
          are not configured in this MVP.
        """
    )

    st.caption(
        "Local JSON persistence is suitable for this single-user MVP "
        "demonstration. A production multi-user deployment requires a "
        "transactional database, access control and deployment-grade "
        "audit infrastructure."
    )


elif page == "What-If Simulator":

    section(
        "Energy Optimization Simulator",
        "Explore hypothetical energy-reduction assumptions against the historical baseline."
    )

    baseline_energy = float(data["Usage_kWh"].sum())
    baseline_co2 = float(data["CO2(tCO2)"].sum())

    co2_factor = (
        baseline_co2 / baseline_energy
        if baseline_energy > 0 else 0
    )

    reduction = st.slider(
        "Assumed energy reduction (%)",
        min_value=0.0,
        max_value=20.0,
        value=5.0,
        step=0.5
    )

    fraction = reduction / 100.0

    energy_reduction = baseline_energy * fraction
    remaining_energy = baseline_energy - energy_reduction

    estimated_co2_reduction = energy_reduction * co2_factor
    remaining_co2 = baseline_co2 - estimated_co2_reduction

    a, b, c, d = st.columns(4)

    a.metric(
        "Baseline recorded energy",
        f"{baseline_energy:,.0f} kWh"
    )

    b.metric(
        "Scenario energy reduction",
        f"{energy_reduction:,.0f} kWh"
    )

    c.metric(
        "Scenario remaining energy",
        f"{remaining_energy:,.0f} kWh"
    )

    d.metric(
        "Estimated CO₂ reduction",
        f"{estimated_co2_reduction:.3f}"
    )

    section("Scenario comparison")

    scenario_values = [0, 2, 5, 10, 15, 20]

    scenario_table = pd.DataFrame({
        "Assumed reduction (%)": scenario_values
    })

    scenario_table["Energy reduction (kWh)"] = (
        baseline_energy *
        scenario_table["Assumed reduction (%)"] / 100
    )

    scenario_table["Remaining energy (kWh)"] = (
        baseline_energy -
        scenario_table["Energy reduction (kWh)"]
    )

    scenario_table["Estimated CO₂ reduction"] = (
        scenario_table["Energy reduction (kWh)"] * co2_factor
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            scenario_table,
            x="Assumed reduction (%)",
            y="Energy reduction (kWh)",
            title="Energy reduction by scenario",
            color_discrete_sequence=["#29D3E2"]
        )

        st.plotly_chart(
            style_figure(fig, 340, False),
            width="stretch"
        )

    with right:
        fig = px.bar(
            scenario_table,
            x="Assumed reduction (%)",
            y="Estimated CO₂ reduction",
            title="Estimated CO₂ reduction by scenario",
            color_discrete_sequence=["#38D9A9"]
        )

        st.plotly_chart(
            style_figure(fig, 340, False),
            width="stretch"
        )

    section("Load-category scenario breakdown")

    load_table = (
        data.groupby("Load_Type", as_index=False)
        .agg(
            baseline_energy_kwh=("Usage_kWh", "sum"),
            interval_count=("Usage_kWh", "size")
        )
    )

    load_table["energy_reduction_kwh"] = (
        load_table["baseline_energy_kwh"] * fraction
    )

    load_table["remaining_energy_kwh"] = (
        load_table["baseline_energy_kwh"] -
        load_table["energy_reduction_kwh"]
    )

    load_table["estimated_co2_reduction"] = (
        load_table["energy_reduction_kwh"] * co2_factor
    )

    st.dataframe(
        load_table.round(3),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download scenario results CSV",
        scenario_table.to_csv(index=False).encode("utf-8"),
        file_name="industrial_energy_what_if_scenarios.csv",
        mime="text/csv",
        width="stretch"
    )

    st.warning(
        "This is an assumption-based what-if calculation, not a measured "
        "or guaranteed saving. CO₂ reduction is estimated using the "
        "historical aggregate dataset ratio. No tariff, production, "
        "equipment or operational constraints are modelled."
    )
# ============================================================
# FOOTER
# ============================================================

st.markdown("""
<hr>
<div class="footer-note">
  INDUSTRIAL ENERGY AI &nbsp; • &nbsp; DECISION-SUPPORT ANALYTICS
  <br>
  Predictions and scenario outputs are estimates, not operational guarantees.
</div>
""", unsafe_allow_html=True)



# BLACK_YELLOW_VISUAL_UPGRADE_V2
st.markdown(r"""
<style>

/* ==========================================
   BLACK × ELECTRIC YELLOW — KPI COMMAND CARDS
   ========================================== */

.kpi-card {
    position: relative !important;
    overflow: hidden !important;
    background: linear-gradient(145deg, #101008 0%, #070707 58%, #030303 100%) !important;
    border: 1px solid rgba(255, 212, 0, 0.42) !important;
    border-radius: 16px !important;
    box-shadow:
        0 0 0 1px rgba(255,212,0,.035),
        0 8px 28px rgba(0,0,0,.55),
        inset 0 1px 0 rgba(255,255,255,.035) !important;
    transition: transform .25s ease, border-color .25s ease,
                box-shadow .25s ease !important;
}

.kpi-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: -120%;
    width: 75%;
    height: 100%;
    pointer-events: none;
    background: linear-gradient(
        105deg,
        transparent,
        rgba(255,212,0,.075),
        transparent
    );
    animation: kpi-scan-v2 6s ease-in-out infinite;
}

.kpi-card:hover {
    transform: translateY(-4px) !important;
    border-color: rgba(255,212,0,.85) !important;
    box-shadow:
        0 0 22px rgba(255,212,0,.12),
        0 14px 35px rgba(0,0,0,.65) !important;
}

.kpi-top {
    color: #D9D1A5 !important;
    position: relative;
    z-index: 1;
}

.kpi-icon {
    color: #FFD400 !important;
    background: rgba(255,212,0,.09) !important;
    border: 1px solid rgba(255,212,0,.25) !important;
    box-shadow: 0 0 13px rgba(255,212,0,.09);
}

.kpi-value {
    color: #FFD400 !important;
    text-shadow: 0 0 12px rgba(255,212,0,.24);
    position: relative;
    z-index: 1;
    animation: kpi-glow-v2 3.5s ease-in-out infinite;
}

.kpi-foot {
    color: #A69D70 !important;
    position: relative;
    z-index: 1;
}

/* ==========================================
   INSIGHT CARDS AND SUPPORTING INFORMATION
   ========================================== */

.insight-card {
    background: linear-gradient(145deg, #101008, #050505 75%) !important;
    border: 1px solid rgba(255,212,0,.27) !important;
    border-radius: 15px !important;
    box-shadow: 0 8px 25px rgba(0,0,0,.4),
                inset 0 1px 0 rgba(255,255,255,.025) !important;
    transition: all .25s ease !important;
}

.insight-card:hover {
    border-color: rgba(255,212,0,.72) !important;
    box-shadow: 0 0 20px rgba(255,212,0,.10) !important;
    transform: translateY(-3px);
}

.insight-label {
    color: #BFB47E !important;
}

.insight-value {
    color: #FFD400 !important;
    text-shadow: 0 0 10px rgba(255,212,0,.17);
}

.insight-copy,
.section-note,
.kpi-foot {
    color: #A8A184 !important;
}

.section-head {
    color: #FFF5C2 !important;
}

.section-head::before {
    background: linear-gradient(180deg, #FFF080, #FFD400, #B87900) !important;
    box-shadow: 0 0 12px rgba(255,212,0,.45);
}

/* Native Streamlit metric cards */
[data-testid="stMetric"] {
    background: linear-gradient(145deg, #101008, #050505) !important;
    border: 1px solid rgba(255,212,0,.35) !important;
    border-radius: 14px !important;
    box-shadow: 0 5px 20px rgba(0,0,0,.4) !important;
}

[data-testid="stMetricLabel"] {
    color: #C9BD83 !important;
}

[data-testid="stMetricValue"] {
    color: #FFD400 !important;
    text-shadow: 0 0 10px rgba(255,212,0,.18);
}

/* ==========================================
   PLOTLY — PREMIUM BLACK CHART PANELS
   ========================================== */

[data-testid="stPlotlyChart"] {
    background: linear-gradient(145deg, #0A0A07, #030303) !important;
    border: 1px solid rgba(255,212,0,.24) !important;
    border-radius: 16px !important;
    padding: 8px 8px 3px !important;
    box-shadow:
        0 8px 28px rgba(0,0,0,.48),
        inset 0 1px 0 rgba(255,255,255,.025) !important;
    transition: border-color .25s ease, box-shadow .25s ease;
}

[data-testid="stPlotlyChart"]:hover {
    border-color: rgba(255,212,0,.55) !important;
    box-shadow: 0 0 20px rgba(255,212,0,.08),
                0 10px 30px rgba(0,0,0,.55) !important;
}

/* Chart titles and axis labels */
.js-plotly-plot .gtitle {
    fill: #FFE778 !important;
}

.js-plotly-plot .xtick text,
.js-plotly-plot .ytick text,
.js-plotly-plot .legend text,
.js-plotly-plot .annotation-text {
    fill: #C9C09B !important;
}

.js-plotly-plot .gridlayer path {
    stroke: rgba(255,212,0,.105) !important;
}

.js-plotly-plot .zerolinelayer path {
    stroke: rgba(255,212,0,.28) !important;
}

/* Moving energy paths on line charts */
.js-plotly-plot .scatterlayer .js-line {
    stroke: #FFD400 !important;
    stroke-dasharray: 11 6;
    animation: chart-flow-v2 2.6s linear infinite;
    filter: drop-shadow(0 0 3px rgba(255,212,0,.35));
}

/* Area chart fill */
.js-plotly-plot .scatterlayer .js-fill {
    fill: rgba(255,212,0,.10) !important;
}

/* Glowing chart markers */
.js-plotly-plot .scatterlayer .point path {
    fill: #FFD400 !important;
    stroke: #FFF2A0 !important;
    filter: drop-shadow(0 0 4px rgba(255,212,0,.55));
}

/* Amber bars */
.js-plotly-plot .barlayer .point path {
    fill: #D9A900 !important;
    stroke: #FFD400 !important;
    stroke-width: .6px;
    filter: drop-shadow(0 0 3px rgba(255,212,0,.2));
    animation: bar-glow-v2 4s ease-in-out infinite;
}

/* Pie chart segments */
.js-plotly-plot .pielayer .slice:nth-child(odd) path {
    fill: #FFD400 !important;
    stroke: #080808 !important;
}

.js-plotly-plot .pielayer .slice:nth-child(even) path {
    fill: #B87900 !important;
    stroke: #080808 !important;
}

/* Hover tooltip */
.js-plotly-plot .hoverlayer .hovertext path {
    fill: #080808 !important;
    stroke: #FFD400 !important;
}

.js-plotly-plot .hoverlayer .hovertext text {
    fill: #FFF1A0 !important;
}

/* Supporting panels and expanders */
[data-testid="stExpander"] {
    background: #080806 !important;
    border: 1px solid rgba(255,212,0,.22) !important;
}

[data-testid="stCaptionContainer"] {
    color: #AAA17B !important;
}

/* ==========================================
   ANIMATION KEYFRAMES
   ========================================== */

@keyframes kpi-scan-v2 {
    0%, 12% { left: -120%; }
    55%, 100% { left: 150%; }
}

@keyframes kpi-glow-v2 {
    0%, 100% { text-shadow: 0 0 7px rgba(255,212,0,.16); }
    50% { text-shadow: 0 0 17px rgba(255,212,0,.42); }
}

@keyframes chart-flow-v2 {
    to { stroke-dashoffset: -34; }
}

@keyframes bar-glow-v2 {
    0%, 100% { opacity: .88; }
    50% { opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
    .kpi-card::before,
    .kpi-value,
    .js-plotly-plot .scatterlayer .js-line,
    .js-plotly-plot .barlayer .point path {
        animation: none !important;
    }
}

</style>
""", unsafe_allow_html=True)
