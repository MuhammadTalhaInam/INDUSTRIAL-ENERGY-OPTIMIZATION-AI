# INDUSTRIAL ENERGY AI

## AI-Based Industrial Energy Optimization and Predictive Analytics System

An interactive, machine-learning-powered analytics application for exploring
industrial energy consumption, forecasting near-term demand, identifying
unusual consumption patterns, and evaluating potential optimization scenarios.

## Key Capabilities

- **Energy Forecasting:** Predicts energy consumption for the next 15-minute interval.
- **Anomaly Intelligence:** Identifies unusual consumption patterns for further inspection.
- **Peak Demand Analytics:** Examines consumption peaks and demand patterns.
- **Power Quality Analytics:** Analyzes power factor and reactive energy indicators.
- **Carbon Intelligence:** Explores recorded energy-related carbon emissions.
- **What-If Simulator:** Evaluates hypothetical energy and emissions reduction scenarios.
- **Interactive Analytics:** Visual dashboards and downloadable reports.

## Technology Stack

- Python
- Streamlit
- Pandas and NumPy
- Scikit-learn
- Random Forest Regression
- Plotly
- Joblib
- OpenPyXL
- ReportLab

## Machine Learning Model

- Selected estimator: Random Forest Regressor
- Forecast horizon: Next 15-minute interval
- Input features: 21 engineered features
- Evaluation approach: Chronological train, validation, and test partitions

### Held-out test evaluation

| Metric | Result |
|---|---:|
| MAE | 4.0306 kWh |
| RMSE | 8.2924 kWh |
| R² | 0.9293 |
| WAPE | 16.3843% |

These are historical held-out test results. They are not a guarantee
of future or live forecasting accuracy.

## Dataset and Important Limitations

The project uses the Steel Industry Energy Consumption dataset containing
35,040 observations at 15-minute intervals from 2018.

The application analyzes historical data. It does not connect to live
industrial sensors or provide real-time plant monitoring.

- Forecasts are model-generated estimates.
- Anomaly flags identify observations for investigation; they do not confirm equipment faults.
- What-if reductions are hypothetical assumptions, not guaranteed savings.
- Carbon estimates depend on the emissions information available in the dataset.
- Peak-demand analytics do not establish actual tariff savings or contractual demand charges.

## Project Structure

```text
INDUSTRIAL_ENERGY_AI/
├── app.py
├── requirements.txt
├── data/
│   └── historical_energy_data.csv
├── models/
│   └── industrial_energy_forecasting_model.joblib
├── config/
│   └── model_metadata.json
└── services/
    ├── feature_engineering.py
    └── forecasting_engine.py
```

The trained model is stored using Git Large File Storage (Git LFS).

## Run Locally

Install the dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push the project repository to GitHub.
2. Ensure the model file is correctly available through Git LFS.
3. Open Streamlit Community Cloud.
4. Create a new app and connect the GitHub repository.
5. Select the `main` branch and `app.py` as the entrypoint.
6. Deploy the application.

Ensure all required data, model, configuration, and service files are
available in the deployed repository.

## Project Purpose

This project demonstrates the application of machine learning,
data analytics, and interactive visualization to industrial energy
consumption analysis and predictive decision support.
