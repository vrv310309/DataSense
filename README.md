# DataSense

**A local-first analytics workspace for preparing, investigating and explaining CSV and Excel data.**

DataSense is a Python + Streamlit application designed to make exploratory analysis more productive. It combines data profiling, guided cleaning, feature engineering, anomaly screening, charting, local AI assistance and portable reports.

## What it can do

### Understand
- Upload CSV, XLSX and XLS files.
- Profile row/column counts, data types, non-null values, missingness and unique values.
- Review descriptive statistics and automatic dataset findings.
- Identify the strongest pairwise numeric correlations.

### Prepare
- Preview cleaning operations before applying them to a working copy.
- Fill numeric missing values with median or mean.
- Fill all missing cells with a chosen value, or drop rows with missing values.
- Remove exact duplicate rows and completely empty columns.
- Reset the working copy to the original upload.
- Engineer numeric features using add, subtract, multiply, divide, percent change and log1p operations.
- Export cleaned data without modifying the uploaded source.

### Investigate and explore
- Screen numeric fields for potential anomalies using IQR or z-scores.
- Explore histograms, box plots, category rankings, scatter plots, time trends and correlation heatmaps.
- Filter rows using text matching or numeric thresholds.
- Export filtered records to CSV.

### Ask your data (optional local AI)
- Connect to a local Ollama service at localhost:11434.
- Discover installed models and ask questions in natural language.
- The connector accepts localhost endpoints only; it does not call a hosted AI provider.
- A question sends column metadata, numeric summary statistics and up to eight sample rows to the local Ollama process. Review the data before using this feature, especially on shared computers.

### Export and document
- Export a Markdown analysis report.
- Export a multi-sheet Excel workbook containing data, column profile, statistics, correlations, anomaly screening and notes.
- Export the current cleaned working dataset as CSV.
- Keep analysis notes during the active Streamlit session.

## React finance and workbook workbench

The React + Vite application is the primary workbench under active development. It supports browser-local CSV and Excel intake, multi-sheet workbook preview, a virtualized grid, local workbook inspection, safe in-session edits and workbook-preserving export. The loopback FastAPI service also provides formula inventory and finance data-health endpoints. The original Streamlit interface remains available as a compatibility application:

    streamlit run app.py

Run the React workbench on Linux:

    cd frontend
    npm install
    npm run dev

In a second terminal, start the local API:

    cd frontend
    npm run api

Open http://localhost:5173. The API binds to 127.0.0.1:8765; Vite proxies /api requests to it. Uploaded workbook data is sent only to this local service for the requested diagnostics and is not saved by the inspection endpoints.

## Run locally

Python 3.10 or newer is recommended.

    git clone https://github.com/vrv310309/DataSense.git
    cd DataSense
    python -m venv .venv

    # Windows PowerShell
    .venv\Scripts\Activate.ps1

    # Linux / macOS
    source .venv/bin/activate

    pip install -r requirements.txt
    streamlit run app.py

Open the local URL printed by Streamlit (usually localhost:8501).

Use **Load sample dataset** in the sidebar to try the bundled sales.csv.

## Finance data health and market-data primitives

The local API exposes `POST /api/finance/validate` for datasets with `ticker`, `date` and `close` columns. The Diagnostics view runs the checks against the active worksheet and reports duplicate ticker/date rows, missing or negative prices, non-finite values, impossible OHLC ranges and unchanged prices spanning the configured stale-price threshold. A supplied trading calendar can be checked explicitly; DataSense does not assume a universal market holiday calendar.

Reusable deterministic functions live in `backend/datasense_api/finance/`:

- `validation.py`: market-data, return, calendar and stale-price checks.
- `marketdata.py`: security-master normalisation, simple/log returns, exact-date FX conversion and public-availability-date filtering for point-in-time fundamentals.

These functions operate only on caller-supplied data. No market-data vendor or cloud service is called. Point-in-time fundamentals require an `available_date`; FX conversion refuses to forward-fill or interpolate missing rates. See `docs/FINANCE_DATA_HEALTH.md` for schemas and limitations.

## Enable the local AI analyst

1. Install Ollama from ollama.com.
2. Start the Ollama service.
3. Download a model, for example:

    ollama pull qwen2.5:3b

4. Open the **AI analyst** tab and select **Check local models**.
5. Choose the model and ask a question.

The AI feature is optional. All other profiling, cleaning, statistical analysis, charting and report generation work without Ollama. DataSense deliberately restricts the AI endpoint to localhost. When you ask a question, a small sample of the dataset is included in the request to your local Ollama process.

## Tests

Run the engine tests with:

    pytest -q

The analytics engine is separated from Streamlit UI code so core dataframe operations can be tested independently. A reproducible performance baseline is available:

    python benchmarks/profile_engine.py --rows 500000

Use the timings on your target hardware to decide whether a Polars/Rust-backed path is justified; do not compare results across different machines as if they were controlled benchmarks.

## Project structure

    DataSense/
    ├── app.py
    ├── datasense/
    │   ├── __init__.py
    │   ├── engine.py
    │   └── ollama.py
    ├── tests/
    │   └── test_engine.py
    ├── requirements.txt
    ├── README.md
    └── sales.csv

## Technology decisions

- **Python, pandas and NumPy:** suitable for the current dataframe workloads and ecosystem.
- **Streamlit:** fast iteration for an interactive analytics MVP.
- **Plotly:** interactive charts.
- **Ollama:** optional local language-model inference.
- **Pytest:** regression tests for pure analytics functions.

### Why Rust is not in the hot path yet

Rust is not being added as a branding exercise. Current work is dominated by dataframe operations already implemented efficiently in pandas/NumPy, and there is not yet benchmark evidence that a custom Rust extension would materially improve the user experience. The code is now modular, so a Rust/PyO3 or Polars-backed component can be introduced behind a stable Python interface if profiling identifies a genuinely expensive operation. A benchmark must demonstrate a meaningful win before adding the extra build and deployment burden.

## Privacy and data handling

Uploaded data is processed by the Streamlit server hosting this app. The application does not intentionally write uploaded files into the repository or transmit data to a cloud AI provider. If the app is hosted remotely, the hosting environment's access, logging, retention and security policies apply. The optional AI feature sends a limited sample and metadata to the local Ollama process on the same computer. Do not upload confidential data to a deployment unless you have reviewed its hosting and access policies.

## Current limitations

- Data cleaning and feature engineering are session-based; there is no persistent project database yet.
- The AI analyst depends on the user's local Ollama installation and model.
- AI responses can be wrong; validate important conclusions against the displayed statistics and source data.
- Anomaly flags are screening indicators, not proof of erroneous records.
- Time trend charts currently aggregate observations by day.
- Very large datasets may require sampling, query pushdown or a columnar execution engine.

## Roadmap

- PDF reports with publication-quality chart layouts.
- Saved projects, reusable cleaning recipes and analysis history.
- Guided data type conversion, date parsing and configurable missingness policies.
- Forecasting, segmentation, statistical tests and richer anomaly diagnostics.
- Optional Polars/Rust acceleration after benchmark-driven profiling.
- Deployment hardening, authentication and multi-user workspaces.

## License

See the repository license file if present.


## Workbook workbench foundation

The React frontend now has a local FastAPI service for read-only workbook diagnostics. It inventories every worksheet in XLSX/XLSM/XLTX/XLTM files, identifies hidden sheets and named ranges, counts formula cells and returns a bounded sample of formula coordinates. CSV structure can also be inspected. No workbook rows are returned by this diagnostics endpoint and uploaded source files are not saved by the endpoint.

Create and activate the Python environment at the repository root, then install the requirements. In one terminal:

    cd frontend
    npm run api

In another terminal:

    cd frontend
    npm run dev

The API listens on 127.0.0.1:8765 and Vite proxies local /api requests to it. The inspection endpoint has a default 30 MiB upload limit, configurable through DATASENSE_MAX_UPLOAD_BYTES. It is read-only: formulas are inventoried, not calculated. Legacy .xls files must be saved as .xlsx for backend inspection; browser preview compatibility is separate.

See WORKBOOK_WORKBENCH_ARCHITECTURE.md for the agreed product architecture, safety boundaries and implementation sequence.
