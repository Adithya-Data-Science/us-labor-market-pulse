# U.S. Labor Market Pulse

Automated employment, unemployment and wage analytics dashboard for ECON 8320, University of Nebraska at Omaha.

## Project
Official national monthly BLS indicators: total nonfarm payroll employment (CES0000000001), unemployment rate (LNS14000000), labor force participation (LNS11300000), employment-population ratio (LNS12300000), and private average hourly earnings (CES0500000003).

- Python and Pandas collect and validate data from the BLS Public Data API.
- GitHub Actions checks monthly releases, merges revisions, and commits updated CSV records only when they change.
- Streamlit reads saved data, not the BLS API at page load.
- Plotly charts, KPI cards, month filters, data quality information, and CSV export are included.

The initial CSV is a BLS-sourced FRED historical snapshot, **not yet confirmed from a successful direct API run**. The first successful GitHub Actions refresh will update the provenance metadata.

## Local setup
Run from the repository root:

    python -m pip install -r requirements.txt
    python -m pytest -q
    streamlit run app.py

To update official API data manually:

    python -m src.pipeline

## Automating
Open GitHub Actions, select **Update BLS employment data**, and run the workflow manually once. The workflow runs periodically afterward and only commits when data or provenance changes. Check that GitHub Actions is allowed write access. Optional BLS_API_KEY secret can enable the registered v2 API.

## Deployment
On https://share.streamlit.io select this GitHub repository, branch main and main file app.py. Once deployed, verify the live site and include its URL in your Canvas submission.

## Data limitations
BLS revisions may update previous observations. There are no October 2025 household-survey observations due to a lapse in collection; missing values are retained, not estimated. The dataset is for descriptive analysis and does not imply causality.

## Submission checklist
GitHub link, live Streamlit URL, public/unlisted five-minute YouTube demo, presentation slides and a 2–5 page single-spaced report.

Source: https://www.bls.gov/developers/
