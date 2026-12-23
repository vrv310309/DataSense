import { useState } from "react";
import { AlertCircle, CheckCircle2, FileCheck2, FileSpreadsheet, RefreshCw, Sheet, ShieldCheck } from "lucide-react";
import "../workbook-audit.css";

export default function WorkbookAuditPanel({
  file,
  sheets = [],
  activeSheet,
  onSelectSheet,
  formulaInventory = [],
  formulaCount = 0,
  formulaInventoryComplete = true,
  cachedErrors = [],
  cachedErrorCount = 0,
}) {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function inspect() {
    if (!file || busy) return;
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      body.append("file", file, file.name);
      const base = import.meta.env.VITE_DATASENSE_API_URL || "";
      const response = await fetch(base + "/api/workbooks/inspect", {
        method: "POST",
        body,
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.detail || ("Local inspection failed (" + response.status + ")."));
      }
      setReport(payload);
    } catch (cause) {
      setError(
        cause?.message?.includes("fetch")
          ? "The local DataSense engine is not running. Open another terminal, enter frontend and run npm run api."
          : cause?.message || "The workbook could not be inspected.",
      );
      setReport(null);
    } finally {
      setBusy(false);
    }
  }

  const workbook = report?.workbook;
  const scan = report?.formula_scan;

  return (
    <section className="workbook-inspector" aria-label="Workbook structure and diagnostics">
      <div className="workbook-inspector-head">
        <div className="workbook-inspector-title">
          <span className="workbook-kicker">WORKBOOK / STRUCTURE</span>
          <strong><FileSpreadsheet size={16} /> {sheets.length} {sheets.length === 1 ? "sheet" : "sheets"} detected in browser</strong>
          <small>Switch sheets without re-importing the workbook. Source file remains unchanged.</small>
        </div>
        <button className="workbook-audit-button" onClick={inspect} disabled={!file || busy}>
          {busy ? <RefreshCw className="spin" size={14} /> : <FileCheck2 size={14} />}
          {busy ? "Inspecting…" : report ? "Refresh diagnostics" : "Inspect workbook"}
        </button>
      </div>

      <div className="workbook-sheet-ribbon" role="tablist" aria-label="Workbook sheets">
        {sheets.map((sheet) => (
          <button
            key={sheet.name}
            className={activeSheet === sheet.name ? "active" : ""}
            onClick={() => onSelectSheet?.(sheet.name)}
            role="tab"
            aria-selected={activeSheet === sheet.name}
          >
            <Sheet size={13} />
            <span>{sheet.name}</span>
            <small>{sheet.rows.length.toLocaleString("en-IN")}</small>
          </button>
        ))}
      </div>

      {!file && (
        <div className="workbook-audit-note">
          <ShieldCheck size={15} />
          Sample dataset loaded. Import an Excel workbook to inspect formulas, hidden sheets and workbook metadata.
        </div>
      )}

      {file && (formulaCount > 0 || cachedErrorCount > 0) && (
        <div className="workbook-formula-review">
          <div className="workbook-audit-section-title">
            <span>FORMULA REVIEW / {activeSheet}</span>
            <span>{formulaCount.toLocaleString("en-IN")} formulas · {cachedErrorCount.toLocaleString("en-IN")} cached errors</span>
          </div>

          {formulaInventory.length > 0 ? (
            <>
              <div className="workbook-audit-table-wrap">
                <table>
                  <thead><tr><th>CELL</th><th>FORMULA</th><th>CACHED RESULT</th></tr></thead>
                  <tbody>
                    {formulaInventory.slice(0, 100).map((item) => (
                      <tr key={item.cell}>
                        <td><code>{item.cell}</code></td>
                        <td><code className="formula-code" title={item.formula}>{item.formula}</code></td>
                        <td>
                          {!item.hasCachedValue ? <span className="formula-cache-missing">NOT CACHED</span>
                            : item.isCachedError ? <span className="formula-cache-error">{String(item.cachedValue)}</span>
                              : <span>{String(item.cachedValue ?? "0")}</span>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {(formulaInventory.length > 100 || !formulaInventoryComplete) && (
                <p className="workbook-formula-cap">
                  Showing up to 100 formula cells from a browser sample of {formulaInventory.length.toLocaleString("en-IN")}.
                  {formulaInventoryComplete ? "" : " The sample is capped at 500 cells."}
                </p>
              )}
            </>
          ) : (
            <div className="workbook-audit-note">Formula cells were counted, but no formula sample is available in the browser preview.</div>
          )}

          {cachedErrorCount > 0 && (
            <div className="workbook-formula-errors">
              <strong>{cachedErrorCount.toLocaleString("en-IN")} cached error cells detected</strong>
              <span>{cachedErrors.slice(0, 30).map((item) => item.cell + " · " + item.value).join("  /  ")}</span>
            </div>
          )}

          <div className="workbook-audit-disclaimer">
            <AlertCircle size={14}/>
            <div>
              <strong>Cached results are not recalculated.</strong>
              <p>Formula text and saved results are read from the uploaded workbook. After input edits, cached results may be stale. DataSense does not evaluate formulas; exported files are flagged for recalculation when opened in Excel-compatible software.</p>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="workbook-audit-error" role="alert">
          <AlertCircle size={15} />
          <span>{error}</span>
        </div>
      )}

      {report && (
        <div className="workbook-audit-results">
          <div className="workbook-audit-status">
            <span><CheckCircle2 size={14} /> LOCAL INSPECTION COMPLETE</span>
            <small>{(report.file.size_bytes / 1024 / 1024).toFixed(2)} MB · {report.file.format.toUpperCase()}</small>
          </div>

          {workbook ? (
            <>
              <div className="workbook-audit-metrics">
                <article><span>WORKSHEETS</span><strong>{workbook.sheet_count}</strong><small>{workbook.visible_sheet_count} visible · {workbook.hidden_sheet_count} hidden</small></article>
                <article><span>FORMULAS FOUND</span><strong>{scan.formula_count.toLocaleString("en-IN")}{scan.complete ? "" : "+"}</strong><small>{scan.complete ? "Scan completed" : "Partial scan · safety limit reached"}</small></article>
                <article><span>DEFINED NAMES</span><strong>{workbook.defined_name_count}</strong><small>Named ranges / names</small></article>
                <article><span>EXTERNAL LINKS</span><strong>{workbook.external_link_count}</strong><small>{workbook.calculation_mode} calculation mode</small></article>
              </div>

              <div className="workbook-audit-sheets">
                <div className="workbook-audit-section-title">SHEET INVENTORY</div>
                <div className="workbook-audit-table-wrap">
                  <table>
                    <thead><tr><th>WORKSHEET</th><th>VISIBILITY</th><th>USED ROWS</th><th>USED COLUMNS</th><th>RANGE</th></tr></thead>
                    <tbody>
                      {workbook.sheets.map((sheet) => (
                        <tr key={sheet.name}>
                          <td>{sheet.name}</td>
                          <td>{sheet.state === "visible" ? "Visible" : "Hidden"}</td>
                          <td>{sheet.rows.toLocaleString("en-IN")}</td>
                          <td>{sheet.columns.toLocaleString("en-IN")}</td>
                          <td><code>{sheet.dimension}</code></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {scan.samples.length > 0 && (
                <div className="workbook-audit-sheets">
                  <div className="workbook-audit-section-title">FORMULA INVENTORY <span>{scan.samples.length} sample cells</span></div>
                  <div className="workbook-audit-table-wrap">
                    <table>
                      <thead><tr><th>SHEET</th><th>CELL</th><th>FORMULA</th></tr></thead>
                      <tbody>
                        {scan.samples.map((item) => (
                          <tr key={item.sheet + "-" + item.cell}>
                            <td>{item.sheet}</td><td><code>{item.cell}</code></td><td><code className="formula-code">{item.formula}</code></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <div className="workbook-audit-disclaimer">
                <AlertCircle size={14} />
                <div>
                  <strong>Formula calculation status is not verified.</strong>
                  {report.warnings.map((warning, index) => <p key={index}>{warning}</p>)}
                  <p>DataSense has inventoried formula cells; it has not recalculated this workbook or validated external formula dependencies.</p>
                </div>
              </div>
            </>
          ) : (
            <div className="workbook-audit-note">
              CSV structure: {report.dataset.rows.toLocaleString("en-IN")} rows · {report.dataset.columns} columns. CSV files do not contain worksheet formulas.
            </div>
          )}
        </div>
      )}
    </section>
  );
}
