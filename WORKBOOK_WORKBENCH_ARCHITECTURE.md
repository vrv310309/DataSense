# DataSense Workbook Workbench — Architecture

## Product decisions

- **Audience:** investment banking and quantitative research, served by two specialist workspaces over one shared data platform.
- **Excel support:** advanced workbook handling. A workbook is a structured document containing sheets, formulas, names, links, styles and calculation settings—not just the first rectangular table.
- **Delivery:** local-first desktop and local web modes, with optional connected integrations. Core import, analysis, editing and export must not require an account, cloud service or AI.

## Architecture

React + TypeScript frontend:
- Shared workbook workbench
- Banking & investment workspace
- Quant research workspace

Local FastAPI service (loopback only):
- Workbook inspection and editing
- Reconciliation and exception management
- Financial and quant calculations

Local processing and persistence:
- OpenPyXL + LibreOffice for workbook structure and recalculation
- Pandas / NumPy / SciPy for numerical analysis
- DuckDB + Parquet for analytical queries and larger datasets
- SQLite for projects, history and audit events

The current React + Vite frontend and existing datasense/engine.py remain in place. Streamlit remains available as a compatibility interface while React becomes the primary product UI. The API is a local service, not a cloud dependency.

## Data and trust boundaries

1. The API binds to 127.0.0.1 by default. Do not change that to 0.0.0.0 for normal desktop use.
2. The browser sends a workbook only to the local API origin. No uploaded workbook is sent to an external service.
3. Uploaded source files are inspected in memory and are not written into the repository or project directory by the inspection endpoint.
4. Every modifying operation will work on a copy and produce an audit event. The uploaded original remains unchanged.
5. A formula read is not a formula calculation. OpenPyXL can inspect and write formulas but does not evaluate them. A calculation adapter may invoke LibreOffice when installed; the UI must identify stale, unavailable or unsupported cached results rather than silently presenting them as recalculated.
6. Workbook features that cannot be preserved safely (for example unsupported embedded objects, macros or external connections) must be flagged before a destructive export.

## First vertical slice

The first slice is intentionally read-only:
- Loopback FastAPI health endpoint.
- CSV shape inspection.
- Excel sheet inventory across all worksheets.
- Visible/hidden sheet metadata.
- Named-range and external-link inventory.
- Formula inventory with sample cell coordinates.
- A bounded scan (2,000,000 cells) and an upload-size limit (30 MiB).
- Tests for a multi-sheet workbook, formulas, hidden sheets and CSV input.

The inspection endpoint does not calculate formulas, edit workbooks, access external links or return worksheet cell data. The browser's current preview remains local and separate.

## Planned shared services

| Service | Responsibilities |
|---|---|
| Workbook catalog | Files, sheets, ranges, named ranges, tables, formula cells and workbook settings |
| Workbook editor | Safe edits, style preservation, sheet operations, copy/paste and export |
| Formula intelligence | Formula tokenization, dependencies, hardcode/formula maps and consistency checks |
| Reconciliation | Multi-key joins, duplicate resolution, tolerances, bridges and traceable exceptions |
| Project store | SQLite metadata, local file references and reproducible operation history |
| Analytical query | DuckDB over imported data and Parquet, with memory-aware execution |
| Calculation adapter | LibreOffice-backed recalc with explicit calculation status |
| Finance data health | Market-data validation, point-in-time filtering, security master normalisation, returns and exact-date FX conversion |

The first finance slice is implemented as pure functions under `backend/datasense_api/finance/` and exposed to the React workbench through the loopback API. It deliberately has no vendor dependency. Portfolio construction, risk, factor research, backtesting, valuation and fixed-income analytics remain subsequent modules; they should build on the validated data contracts rather than introduce ad hoc parsing in each workspace.

## Implementation order

1. Workbook workbench: multi-file and multi-sheet intake, virtualized grid, keyboard navigation, filtering, sorting, formula inspection, save/reopen and export.
2. Reconciliation Studio: multiple keys, duplicates, missing/mismatched records, numeric tolerances and exception traceability.
3. Banking toolkit: statement spreading, model checks, DCF, comparables, scenarios and variance analysis.
4. Quant lab: return/risk analytics, factor work, portfolio diagnostics and validated backtests.
5. Delivery: Tauri desktop packaging, optional connected adapters, installation and update workflows.

## Local development

From the repository root, create a Python environment, install requirements, then open two terminals:

Terminal 1:
    cd frontend
    npm run api

Terminal 2:
    cd frontend
    npm run dev

The API listens on 127.0.0.1:8765; Vite runs at localhost:5173. The API accepts uploads up to 30 MiB for the initial inspection endpoint. The limit is configurable with DATASENSE_MAX_UPLOAD_BYTES. This is a conservative first limit for the current low-memory target; larger workbook support will use streaming and explicit resource budgets rather than simply raising the limit.
