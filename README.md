# DataSense

**A local-first financial workbook workspace for inspecting, validating and safely editing CSV and Excel data.**

DataSense combines a React + Vite workbench with a Python + FastAPI local service. A separate Streamlit analytics application remains available for exploratory data analysis. The project is under active development; limitations below are intentional boundaries, not promises of full Excel compatibility.

## Current capabilities

### React financial workbench
- Import CSV and Excel-family files in the browser, including multi-sheet workbooks.
- Inspect workbook structure and formula inventory through the local API.
- Review formula findings and trace supported formula precedents/dependents.
- Run deterministic finance-data checks, including date/price structure validation.
- Review and edit supported cells in a session; formula and protected cells are locked.
- Export supported Excel-family workbooks as a separate edited copy.
- Use the official SheetJS 0.20.3 distribution for browser-side Excel parsing; the old npm-registry release is outdated and has known advisories.
- Keep the API bound to loopback (127.0.0.1) for local use.

### Streamlit analytics application
- Profile tabular data, missingness, types, descriptive statistics and correlations.
- Preview common cleaning operations and apply them to a working copy.
- Explore distributions, categories, time trends and potential anomalies.
- Export cleaned data and analysis reports.
- Optionally connect to a local Ollama service for natural-language analysis.

## Important limitations
- DataSense does not calculate Excel formulas. Cached formula results can become stale after edits; recalculate the exported workbook in Excel or another compatible spreadsheet application.
- Formula parsing and dependency tracing do not cover every Excel feature (for example, all structured-reference, dynamic-array and 3-D-reference behavior).
- Finance checks are deterministic review signals, not investment, accounting or audit certification.
- The React workbench's browser preview and backend inspection/export endpoints have different file-format and size limits. Check the relevant error message for the active limit.
- The Streamlit application and React workbench are separate interfaces; not every Streamlit feature is available in the React workbench.
- The local Ollama integration is optional and is not required to use the deterministic workbook tools.

## Requirements
- Python 3.10 or newer
- Node.js 20 or newer and npm
- Linux, macOS or Windows

## Run the React workbench on Linux

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

In Terminal 1, start the local API:

```bash
cd frontend
npm ci
npm run api
```

In Terminal 2, start the frontend:

```bash
cd frontend
npm run dev
```

Open http://localhost:5173. Keep both terminals running while using the workbench. The API health endpoint is http://127.0.0.1:8765/api/health and local API documentation is http://127.0.0.1:8765/api/docs.

To build the production frontend:

```bash
cd frontend
npm ci
npm run build
```

## Run the Streamlit analytics application

From the repository root, with the Python virtual environment activated:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Run tests

From the repository root, with the Python virtual environment activated:

```bash
python -m pytest -q
python -m compileall -q backend datasense
```

For the frontend production build:

```bash
cd frontend
npm ci
npm run build
```

## Repository layout

```text
DataSense/
├── app.py                       # Streamlit application
├── datasense/                   # Existing analytics engine
├── backend/datasense_api/       # Local FastAPI workbook and finance services
├── frontend/                    # React + Vite workbench
├── tests/                       # Python regression tests
├── requirements.txt
└── README.md
```

## Privacy and local processing

The React development server and API are configured to bind to loopback by default. Uploaded workbook data is processed by the local browser and/or local API according to the selected workflow; the API does not need a hosted AI service. The optional Ollama workflow sends selected dataset context to the Ollama process configured on the same machine. Do not expose the local API or development server to an untrusted network.

## Contributing

Bug reports should include the operating system, Python and Node versions, the exact command, the complete error output and (where possible) a small synthetic workbook that reproduces the issue. Never attach confidential financial workbooks or personal data to a public issue.

## License

MIT — see [LICENSE](LICENSE).
