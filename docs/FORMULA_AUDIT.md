# Formula Audit

Formula Audit adds read-only formula quality checks and dependency tracing to the workbook Diagnostics view.

## Capabilities

- Inventory formulas and saved/cached values in XLSX, XLSM, XLTX and XLTM workbooks.
- Flag broken references, unresolved names, external workbook references, cached Excel errors, missing cached values and volatile functions.
- Identify embedded numeric constants and formula-pattern inconsistencies as review candidates.
- Detect circular formula groups using a bounded dependency graph.
- Trace formula precedents and dependents for an individual cell.
- Navigate from a trace result to the corresponding worksheet cell in the virtualized grid.

## API

- `POST /api/workbooks/audit` — multipart upload field `file`.
- `POST /api/workbooks/trace` — multipart fields `file`, `sheet`, `cell`, and optional `depth`.

The upload cap is shared with the existing workbook endpoints and defaults to 30 MiB. Set `DATASENSE_MAX_UPLOAD_BYTES` to override it.

## Important limitations

DataSense does not evaluate formulas, recalculate workbooks, refresh cached results or modify the uploaded file. A clean audit is not proof that a financial model is correct. Structured references, dynamic-array spill behavior, 3-D references and sheet-scoped names are not fully traced. Circular analysis stops at a fixed dependency-edge budget and explicitly reports when incomplete. Pattern and hardcode findings are review candidates, not proof of an error.

All processing remains within the local FastAPI service.
