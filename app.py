import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

ROOT = Path(__file__).resolve().parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.forecasting_engine import IndustrialForecastingEngine

st.set_page_config(
    page_title="Industrial Energy AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 85% 5%, #102b45 0%, transparent 30%),
        #080e19;
    color: #e7eef8;
}

section[data-testid="stSidebar"] {
    background: #0c1625;
    border-right: 1px solid #1d3045;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

.hero {
    padding: 25px 28px;
    border: 1px solid #24435b;
    border-radius: 18px;
    background: linear-gradient(120deg, #10243a, #111d32 65%, #142c40);
    margin-bottom: 24px;
}

.hero h1 {
    font-size: 2.1rem;
    font-weight: 800;
    margin: 0;
    color: #f1f7ff;
}

.hero p {
    color: #a8bdd1;
    margin: 8px 0 0;
}

.metric-card {
    background: linear-gradient(145deg, #14243a, #101b2b);
    border: 1px solid #263c55;
    border-radius: 15px;
    padding: 18px 20px;
    min-height: 115px;
}

.metric-label {
    color: #9bb1c8;
    font-size: 0.83rem;
    font-weight: 600;
}

.metric-value {
    color: #f1f7ff;
    font-size: 1.75rem;
    font-weight: 800;
    margin-top: 8px;
}

.metric-note {
    color: #42d6ce;
    font-size: 0.78rem;
    margin-top: 4px;
}

.section-heading {
    color: #e9f2ff;
    font-weight: 700;
    font-size: 1.15rem;
    margin: 20px 0 12px;
}

div[data-testid="stMetric"] {
    background: #122238;
    border: 1px solid #263e57;
    padding: 15px;
    border-radius: 14px;
}

.stButton button {
    border-radius: 9px;
    border: 1px solid #267f9d;
    background: linear-gradient(90deg, #087e9b, #2563eb);
    color: white;
    font-weight: 700;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_engine():
    return IndustrialForecastingEngine(
        ROOT / "models" / "industrial_energy_forecasting_model.joblib"
    )


@st.cache_data
def load_data():
    data = pd.read_csv(
        ROOT / "data" / "historical_energy_data.csv"
    )

    data["timestamp"] = pd.to_datetime(data["timestamp"])

    return data.sort_values("timestamp").reset_index(drop=True)


try:
    engine = load_engine()
    data = load_data()

except Exception as exc:
    st.error(f"Application initialization failed: {exc}")
    st.stop()


st.sidebar.markdown("## ⚡ INDUSTRIAL ENERGY AI")
st.sidebar.caption("PLANT INTELLIGENCE PLATFORM")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Executive Overview",
        "Energy Forecasting",
        "Anomaly Intelligence",
        "Peak Demand",
        "Power Quality",
        "Carbon Intelligence",
        "What-If Simulator"
    ]
)

st.sidebar.divider()
st.sidebar.caption("MODEL STATUS")
st.sidebar.success("Random Forest • Loaded")
st.sidebar.caption("Forecast horizon: 15 minutes")
st.sidebar.caption("Historical dataset: 2018")


st.markdown("""
<div class="hero">
    <h1>Industrial Energy Intelligence</h1>
    <p>AI-powered forecasting, operational analytics and energy optimization.</p>
</div>
""", unsafe_allow_html=True)


if page == "Executive Overview":

    st.subheader("Executive Overview")

    total_energy = data["Usage_kWh"].sum()
    avg_energy = data["Usage_kWh"].mean()
    peak_energy = data["Usage_kWh"].max()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Recorded Energy", f"{total_energy:,.1f} kWh")
    c2.metric("Average Interval", f"{avg_energy:.2f} kWh")
    c3.metric("Peak Interval", f"{peak_energy:.2f} kWh")
    c4.metric("Historical Records", f"{len(data):,}")

    st.markdown('<div class="section-heading">Monthly Energy Profile</div>',
                unsafe_allow_html=True)

    monthly = (
        data.assign(month=data["timestamp"].dt.month)
        .groupby("month", as_index=False)["Usage_kWh"]
        .sum()
    )

    fig = px.bar(
        monthly,
        x="month",
        y="Usage_kWh",
        labels={
            "month": "Month",
            "Usage_kWh": "Energy (kWh)"
        },
        template="plotly_dark"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=20, b=10)
    )

    st.plotly_chart(fig, use_container_width=True)

    st.info(
        "Historical dataset covers 2018. Recorded energy totals "
        "should be interpreted according to the source dataset's "
        "measurement semantics."
    )


elif page == "Energy Forecasting":

    st.subheader("Next 15-Minute Energy Forecast")

    st.write(
        "Generate a forecast using the latest available historical "
        "measurements and the verified Random Forest model."
    )

    if st.button("Generate Next-Interval Forecast", use_container_width=True):

        try:
            result = engine.predict_next(data)

            st.success("Forecast generated successfully.")

            a, b = st.columns(2)

            a.metric(
                "Predicted Energy",
                f"{result['predicted_usage_kwh']:.2f} kWh"
            )

            b.metric(
                "Forecast Timestamp",
                result["forecast_timestamp"].strftime(
                    "%Y-%m-%d %H:%M"
                )
            )

            st.caption(
                "This is a model prediction based on the latest "
                "available historical observations, not a live sensor feed."
            )

            with st.expander("Inspect model input features"):
                st.dataframe(
                    result["features"].T.rename(
                        columns={result["features"].index[0]: "Value"}
                    ),
                    use_container_width=True
                )

        except Exception as exc:
            st.error(f"Forecast generation failed: {exc}")


else:

    st.subheader(page)

    st.info(
        "This module is scheduled for integration in the next "
        "development phases. Its underlying analytical results "
        "will be connected to the Streamlit interface."
    )


st.divider()

st.caption(
    "INDUSTRIAL ENERGY AI  |  Decision-support analytics  |  "
    "Predictions and scenario outputs are estimates, not guarantees."
)
