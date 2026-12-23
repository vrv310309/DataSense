import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle, AlertTriangle, CheckCircle2, ChevronRight, Info,
  RefreshCw, ScanSearch, ShieldCheck,
} from "lucide-react";
import "../formula-audit.css";

const SEVERITY = {
  error: { label: "Errors", Icon: AlertCircle },
  warning: { label: "Warnings", Icon: AlertTriangle },
  info: { label: "Notes", Icon: Info },
};

const LABELS = {
  broken_reference: "Broken reference",
  unresolved_name: "Unresolved defined name",
  circular_reference: "Circular reference",
  inconsistent_formula: "Inconsistent formula",
  hardcoded_value_in_formula_range: "Hardcoded value in formula run",
  hardcoded_constant_in_formula: "Hardcoded constant in formula",
  cached_error: "Cached Excel error",
  missing_cached_value: "Missing cached result",
  external_reference: "External workbook reference",
  external_links_present: "External workbook links",
  volatile_function: "Volatile function",
  unsupported_reference: "Unsupported reference",
  unsupported_structured_reference: "Structured reference",
  unsupported_name_definition: "Unsupported defined name",
  formula_not_analysed: "Formula not analysed",
  hidden_sheet_formulas: "Formulas on hidden sheet",
};

async function post(path, file, fields = {}) {
  const body = new FormData();
  body.append("file", file, file.name);
  Object.entries(fields).forEach(([key, value]) => body.append(key, String(value)));
  const base = import.meta.env.VITE_DATASENSE_API_URL || "";
  const response = await fetch(base + path, { method: "POST", body });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || "Local formula audit failed (" + response.status + ").");
  return payload;
}

function friendly(error) {
  return error?.message?.includes("fetch")
    ? "The local DataSense engine is not running. Start it with npm run api from the frontend directory."
    : error?.message || "The workbook could not be audited.";
}

function PrecedentNode({ node }) {
  return (
    <li>
      <span className={"fa-node fa-node-" + node.kind}>{node.reference}</span>
      {node.formula && <code className="fa-formula">{node.formula}</code>}
      {node.children?.length > 0 && <ul>{node.children.map((child, index) => <PrecedentNode key={index} node={child}/>)}</ul>}
    </li>
  );
}

export default function FormulaAuditPanel({ file, onNavigate }) {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [severity, setSeverity] = useState("all");
  const [selected, setSelected] = useState(null);
  const [trace, setTrace] = useState(null);
  const [traceBusy, setTraceBusy] = useState(false);
  const [traceError, setTraceError] = useState("");
  const requestRef = useRef(0);

  const isExcel = Boolean(file && /\.(xlsx|xlsm|xltx|xltm)$/i.test(file.name));

  useEffect(() => {
    requestRef.current += 1;
    setReport(null);
    setError("");
    setSelected(null);
    setTrace(null);
    setTraceError("");
    setBusy(false);
    setTraceBusy(false);
  }, [file]);

  async function run() {
    if (!isExcel || busy) return;
    const requestId = ++requestRef.current;
    setBusy(true);
    setError("");
    setSelected(null);
    setTrace(null);
    setTraceBusy(false);
    setTraceError("");
    try {
      const result = await post("/api/workbooks/audit", file);
      if (requestRef.current === requestId) setReport(result);
    } catch (cause) {
      if (requestRef.current === requestId) {
        setReport(null);
        setError(friendly(cause));
      }
    } finally {
      if (requestRef.current === requestId) setBusy(false);
    }
  }

  async function inspectCell(finding) {
    const requestId = ++requestRef.current;
    setSelected(finding.id);
    setTrace(null);
    setTraceBusy(false);
    setTraceError("");
    if (!finding.sheet || !finding.cell) return;
    setTraceBusy(true);
    try {
      const result = await post("/api/workbooks/trace", file, {
        sheet: finding.sheet, cell: finding.cell, depth: 3,
      });
      if (requestRef.current === requestId) setTrace(result);
    } catch (cause) {
      if (requestRef.current === requestId) setTraceError(friendly(cause));
    } finally {
      if (requestRef.current === requestId) setTraceBusy(false);
    }
  }

  const visible = useMemo(
    () => (report?.findings || []).filter((item) => severity === "all" || item.severity === severity),
    [report, severity],
  );
  const summary = report?.summary;

  return (
    <section className="fa-panel" aria-label="Formula audit">
      <header className="fa-head">
        <div>
          <span className="fa-kicker">FORMULA AUDIT / READ ONLY</span>
          <h3>Find issues. Follow dependencies.</h3>
          <p>Checks formula text and saved values. DataSense does not calculate or modify the source workbook.</p>
        </div>
        <button className="fa-run" onClick={run} disabled={!isExcel || busy}>
          {busy ? <RefreshCw className="fa-spin" size={14}/> : <ScanSearch size={14}/>}
          {busy ? "Auditing…" : report ? "Run again" : "Run formula audit"}
        </button>
      </header>

      {!isExcel && <div className="fa-note"><ShieldCheck size={15}/> Import an XLSX, XLSM, XLTX or XLTM workbook. CSV files and the sample dataset do not contain formulas.</div>}
      {error && <div className="fa-error" role="alert"><AlertCircle size={15}/>{error}</div>}

      {report && (
        <>
          <div className="fa-state"><AlertCircle size={14}/><div><strong>{report.calculation_state.label}</strong><span>A clean audit means no issues were found by these checks, not that the model is correct.</span></div></div>
          <div className="fa-metrics">
            <article><span>FORMULAS</span><strong>{summary.formula_count.toLocaleString("en-IN")}</strong><small>{summary.complete ? "Scan complete" : "Partial scan · safety limit"}</small></article>
            <article><span>ERRORS</span><strong>{summary.error}</strong><small>{summary.circular_groups} circular group(s)</small></article>
            <article><span>WARNINGS</span><strong>{summary.warning}</strong><small>Review candidates</small></article>
            <article><span>NOTES</span><strong>{summary.info}</strong><small>Informational</small></article>
          </div>
          {!summary.cycle_scan_complete && <p className="fa-cap">Circular-reference analysis reached its dependency-edge limit. No partial cycle result is shown.</p>}
          <div className="fa-filters" role="tablist" aria-label="Filter findings">
            {["all", "error", "warning", "info"].map((key) => (
              <button key={key} role="tab" aria-selected={severity === key} className={severity === key ? "active" : ""} onClick={() => setSeverity(key)}>
                {key === "all" ? "All findings" : SEVERITY[key].label}
              </button>
            ))}
          </div>
          <div className="fa-body">
            <div className="fa-list" role="list">
              {!visible.length && <div className="fa-empty">No findings in this category.</div>}
              {visible.map((item) => {
                const Icon = SEVERITY[item.severity].Icon;
                return (
                  <button key={item.id} role="listitem" className={"fa-item fa-sev-" + item.severity + (selected === item.id ? " selected" : "")} onClick={() => inspectCell(item)}>
                    <Icon size={15}/>
                    <span className="fa-item-main"><strong>{LABELS[item.code] || item.code}</strong><span>{item.message}</span></span>
                    {item.cell && <code>{item.sheet}!{item.cell}</code>}
                    <ChevronRight size={14}/>
                  </button>
                );
              })}
              {Object.keys(report.truncated || {}).length > 0 && <p className="fa-cap">Some findings were omitted at the per-category display limit: {Object.entries(report.truncated).map(([code, count]) => (LABELS[code] || code) + " (" + count + ")").join(", ")}.</p>}
            </div>
            <aside className="fa-trace" aria-live="polite">
              {!selected && <div className="fa-empty">Select a finding to inspect its formula, precedents and dependents.</div>}
              {traceBusy && <div className="fa-empty"><RefreshCw className="fa-spin" size={14}/> Tracing dependencies…</div>}
              {traceError && <div className="fa-error"><AlertCircle size={15}/>{traceError}</div>}
              {trace && (
                <>
                  <div className="fa-trace-head"><code>{trace.sheet}!{trace.cell}</code><button onClick={() => onNavigate?.(trace.sheet, trace.cell)}>Go to cell</button></div>
                  {trace.is_formula ? <code className="fa-formula-block">{trace.formula}</code> : <p className="fa-muted">Typed value: {String(trace.cached_value ?? "empty")}</p>}
                  <p className="fa-muted">Saved result: {trace.calculation_state === "cached" ? String(trace.cached_value) : trace.calculation_state === "not_calculated" ? "Not calculated in saved file" : "Constant value"}</p>
                  <h4>Precedents</h4>
                  {trace.precedents.length ? <ul className="fa-tree">{trace.precedents.map((node, index) => <PrecedentNode key={index} node={node}/>)}</ul> : <p className="fa-muted">No formula precedents.</p>}
                  <h4>Dependents ({trace.dependent_count})</h4>
                  {trace.dependents.length ? <ul className="fa-deps">{trace.dependents.slice(0, 30).map((item) => <li key={item.reference}><code>{item.reference}</code><code className="fa-formula">{item.formula}</code></li>)}</ul> : <p className="fa-muted">No formula uses this cell.</p>}
                  {trace.dependent_count > 30 && <p className="fa-cap">Showing 30 of {trace.dependent_count} dependents.</p>}
                </>
              )}
            </aside>
          </div>
          <details className="fa-limits"><summary>Coverage and limitations</summary><ul>{report.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul></details>
        </>
      )}
    </section>
  );
}
