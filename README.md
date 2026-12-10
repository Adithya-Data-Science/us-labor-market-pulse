# U.S. Labor Market Pulse

**ECON 8320 — Tools for Data Analysis | University of Nebraska at Omaha**

A publicly deployed, interactive U.S. labor-market dashboard using official monthly employment data from the Bureau of Labor Statistics (BLS). The application separates data collection from visualization: a GitHub Actions workflow updates committed CSV data, and Streamlit displays that stored data without calling the API on each page visit.

**Live dashboard:** https://us-labor-market-pulse.streamlit.app/

## Labor-market indicators

| Indicator | BLS series ID | Unit |
| --- | --- | --- |
| Total nonfarm payroll employment | `CES0000000001` | Thousands of jobs |
| Unemployment rate | `LNS14000000` | Percent |
| Labor force participation rate | `LNS11300000` | Percent |
| Employment-to-population ratio | `LNS12300000` | Percent |
| Average hourly earnings, total private | `CES0500000003` | U.S. dollars per hour |

The committed dataset currently contains **47 monthly observations from January 2023 through November 2026**. The latest committed data were refreshed from the **official BLS Public Data API** by a successful GitHub Actions run. These figures can change when BLS publishes new data or revisions.

## Run this project on another computer

Requirements: Python 3.11+ and internet access only if you want to run the BLS update script. The dashboard and tests work with the CSV data already included in the repository.

1. Clone the public repository and enter its directory:

   ```bash
   git clone https://github.com/Adithya-Data-Science/us-labor-market-pulse.git
   cd us-labor-market-pulse
   ```

2. Create a virtual environment and install the dependencies:

   ```bash
   python -m venv .venv
   ```

   Activate it using `.\.venv\Scripts\Activate.ps1` in **Windows PowerShell**, `.venv\Scripts\activate.bat` in Windows Command Prompt, or `source .venv/bin/activate` on macOS/Linux. Then run:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Run the automated tests:

   ```bash
   python -m pytest -q
   ```

4. Launch the application:

   ```bash
   streamlit run app.py
   ```

   Streamlit prints a local URL, usually `http://localhost:8501`. No API key is required to view the existing dashboard.

## Data processing and automation

- **`src/pipeline.py`** requests the five official BLS time series, converts monthly observations into a consistent table, validates month labels, rejects duplicate series/month entries, preserves genuine missing values, and incorporates BLS revisions.
- **`src/analytics.py`** computes month-over-month and year-over-year changes. Missing observations do not become invented values or invalid adjacent-month differences.
- **`data/labor_market.csv`** stores the monthly observations used by Streamlit; **`data/metadata.json`** records data source and refresh information.
- **`app.py`** provides interactive Plotly charts, five headline indicators, historical month filters, a data-quality section, and downloadable CSV data.
- **`tests/`** includes offline pipeline and dashboard regression tests.
- **`.github/workflows/tests.yml`** runs Python checks on changes.
- **`.github/workflows/update_bls.yml`** contains the scheduled GitHub Actions BLS refresh. It also supports manual execution from the Actions tab. Updated data are committed only when new or revised observations exist.

To fetch updated BLS observations manually, run:

```bash
python -m src.pipeline --output data/labor_market.csv --metadata data/metadata.json
```

The public v1 BLS API is used without a key. The optional `BLS_API_KEY` environment variable enables the registered v2 API. GitHub scheduled workflows may run later than their nominal cron time; a successful manually triggered workflow has already verified the collection and commit process.

## Data quality and interpretation

BLS releases can revise prior months. Unemployment, participation, and employment-population observations for **October 2025** are unavailable because the household survey was not collected; the project preserves those cells as missing rather than estimating or interpolating them. Payroll employment and hourly earnings for that month remain available from the establishment survey.

Payroll employment is presented in thousands, percentages and percentage-point changes are distinguished, and average hourly earnings are nominal dollars. Findings are descriptive and should not be interpreted as causal effects or predictions.

## Project deliverables

- **Live application:** https://us-labor-market-pulse.streamlit.app/
- **Code and data:** https://github.com/Adithya-Data-Science/us-labor-market-pulse
- **Data refresh and test evidence:** GitHub repository **Actions** tab
- **Course report, presentation slides, and five-minute demonstration video:** submitted separately as required by ECON 8320

**Source:** [U.S. Bureau of Labor Statistics API documentation](https://www.bls.gov/developers/home.htm).
