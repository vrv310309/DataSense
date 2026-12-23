# DataSense product roadmap

DataSense is a local-first financial workbench for investment banking, investment research and quantitative analysis. Its advantage should be trustworthy spreadsheet work: preserve source files, make every transformation inspectable, and reduce repetitive analyst work. AI and connected data are optional extensions, never prerequisites for core workflows.

## Product principles

- **Excel-native, not Excel-shaped:** retain workbook structure, formulas, formatting, names, links, hidden content and sheet relationships wherever possible.
- **Reversible by default:** preview changes, preserve originals, provide undo/version snapshots and export a separate output.
- **Traceable outputs:** every result should show its source, method, assumptions, timestamp and any warnings.
- **Honest calculation state:** distinguish formula text, cached values and recalculated values. Never imply that a formula was recalculated when it was not.
- **Local-first:** no cloud account or network connection required for core import, inspection, analysis and export.
- **Analyst speed:** keyboard-first navigation, batch operations, templates, reusable checks and large-workbook performance.

## Current workbook foundation

The first safe-editing slice is being implemented in the workbench:

- Imported modern Excel files retain their original upload as the export source; edits are tracked separately in the local session.
- Individual formula cells, array/shared-formula ranges and the non-anchor cells of merged ranges are read-only in the grid and backend.
- The active-sheet formula review shows formula text, saved/cached results, missing cached values and cached error cells; it does not evaluate formulas.
- XLSX, XLSM, XLTX and XLTM export patches only the targeted worksheet XML cells; other workbook package entries are copied through unchanged.
- Export creates a new `-edited` file, preserves existing cell style attributes, and flags formula caches for recalculation when an Excel-compatible application opens the output.
- DataSense does not calculate formulas. Cached formula results shown in the grid may be stale after input edits; recalculation is requested on open, not performed by DataSense.
- Legacy XLS and CSV do not use the workbook-preserving export path. CSV remains available as a flat active-sheet export.
- This is a deliberately bounded first slice, not a claim of complete Excel round-trip compatibility. Real-world feature coverage and regression fixtures must expand before broad compatibility is advertised.

## Priority 0 — make the workbook trustworthy

1. **Excel fidelity and safe editing**
   - Preserve styles, number formats, merged cells, row/column dimensions, freeze panes, filters, tables, data validation, conditional formatting, charts, images, named ranges, hidden sheets and VBA in macro-enabled files.
   - Keep formula cells distinct from hard-coded values; identify formulas overwritten by constants.
   - Export to a new file by default; show a change log and before/after preview.
   - Add undo/redo, autosave recovery and version snapshots.
2. **Formula intelligence**
   - Formula inventory, dependency and precedent tracing, circular-reference detection, broken-reference and external-link warnings.
   - Flag inconsistent formulas across a row/column, hard-coded numbers inside formula ranges, stale cached values and unsupported functions.
   - Optional LibreOffice recalculation adapter with explicit calculation status and compatibility warnings.
3. **Workbook QA**
   - Blank/error/outlier scans, duplicate keys, inconsistent units, date gaps, mixed currencies, sign convention checks and suspicious hardcodes.
   - Configurable rules with severity, reviewer notes, resolved/waived state and exportable issue log.
4. **Excel productivity**
   - Find/replace across sheets, multi-sheet search, go-to cell/name, formula bar, paste-special, fill down/right, keyboard shortcuts and named-range browser.
   - Sheet compare, workbook compare, duplicate-sheet detection and safe bulk rename.

## Priority 1 — banking and investment workflows

1. **Reconciliation studio**
   - Match two or more files on selected keys; exact, composite-key and tolerance-based matching.
   - Classify matched, unmatched, one-to-many, many-to-one and value-difference exceptions.
   - Fuzzy matching as an opt-in suggestion, never an invisible automatic match.
   - Drill from summary to source rows; retain match rationale and reviewer sign-off.
2. **Three-statement model checks**
   - Balance-sheet balance, cash roll-forward, debt roll-forward, retained earnings bridge and cash-flow consistency.
   - Historical/forecast period labelling, actual/estimate/assumption tagging and formula consistency checks.
   - Model input/assumption register and sensitivity tables.
3. **Valuation toolkit**
   - DCF, WACC, terminal value, enterprise-to-equity bridge, trading comparables and transaction comparables.
   - Scenario and sensitivity matrices with transparent inputs, units, dates and source references.
   - Output tables that can be copied back into Excel without flattening the model's logic.
4. **Transaction and diligence support**
   - Sources & uses, capitalization table, debt schedule, accretion/dilution, purchase price allocation and operating model templates.
   - Data-room file index, diligence request tracker and document-to-model source references.

## Priority 2 — quant research and portfolio analysis

1. **Research data lab**
   - CSV/Parquet/Excel ingestion, schema detection, date/time and timezone handling, missingness reports and dataset versioning.
   - Join diagnostics, survivorship/look-ahead warnings and point-in-time data flags where metadata permits.
2. **Backtesting workbench**
   - Reproducible strategy definitions, transaction costs, slippage, corporate actions and benchmark comparison.
   - Walk-forward and out-of-sample testing; guardrails against look-ahead bias and leakage.
   - Performance metrics: CAGR, volatility, Sharpe, Sortino, max drawdown, turnover, hit rate and exposure.
3. **Risk analytics**
   - Position and factor exposure, concentration, correlation, rolling volatility, drawdown, VaR/expected shortfall with method labels.
   - Stress tests and scenario shocks; show assumptions and limitations rather than presenting a single risk number as certainty.
4. **Portfolio construction**
   - Constraints-based weights, rebalancing proposals, transaction-cost estimates and explainable constraint violations.
   - Compare proposed and current portfolios; never silently submit trades.

## Priority 3 — institutional workflow and optional connected services

- Review queues, comments, sign-off, audit log and role-based permissions for a future team deployment.
- Reusable firm templates, house style, approved formulas and policy checks.
- Optional market-data, filings, cloud storage and collaboration connectors with provider attribution and entitlement checks.
- Optional AI assistant for explaining formulas, drafting commentary and suggesting checks. It must cite workbook cells/sources, label generated content, ask before editing, and run locally or through an explicitly selected provider.
- Report and presentation output with source-to-chart and source-to-cell traceability.

## Suggested build sequence

| Sequence | Deliverable | Why it comes first |
|---|---|---|
| 1 | Excel-preserving edit/export + undo | Prevents damage and makes the tool safe for real analyst files |
| 2 | Formula and workbook QA | Finds high-cost model errors before analysis |
| 3 | Reconciliation studio | A frequent, measurable analyst task with a clear exception workflow |
| 4 | Three-statement checks + DCF/sensitivities | High-value banking workflows built on reliable workbook foundations |
| 5 | Quant data lab + backtesting | Builds on robust ingestion, versioning and reproducibility |
| 6 | Audit/review and optional connectors/AI | Institutional collaboration after local workflows are dependable |

## Explicit non-goals for the first release

- Do not build a generic AI chatbot as the centre of the product.
- Do not claim full Excel compatibility until round-trip tests cover the relevant workbook features.
- Do not silently recalculate, fuzzy-match, overwrite or upload user files.
- Do not make every roadmap module appear clickable before it has a working end-to-end workflow.
