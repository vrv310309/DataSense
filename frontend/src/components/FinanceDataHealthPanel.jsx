import { useEffect, useState } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, RefreshCw, ShieldCheck } from "lucide-react";
import "../finance-data-health.css";

const API = import.meta.env.VITE_DATASENSE_API_URL || "";

export default function FinanceDataHealthPanel({ rows = [], columns = [] }) {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    if (!rows.length) {
      setReport(null);
      setError("");
      setBusy(false);
      return () => controller.abort();
    }
    if (rows.length > 50000 || columns.length > 250) {
      setReport(null);
      setBusy(false);
      setError("Data health is limited to 50,000 rows and 250 columns per request. The full dataset was not partially validated.");
      return () => controller.abort();
    }
    setBusy(true);
    setError("");
    setReport(null);
    const records = rows.map((row) => Object.fromEntries(columns.map((column) => [column, row[column] ?? null])));
    fetch(API + "/api/finance/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ records }),
      signal: controller.signal,
    })
      .then(async (response) => {
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.detail || "Finance data validation failed.");
        return payload;
      })
      .then((payload) => { if (active) setReport(payload); })
      .catch((cause) => {
        if (active && cause.name !== "AbortError") {
          setError(cause.message?.includes("fetch")
            ? "The local DataSense API is unavailable. Start the API service to run finance data checks."
            : cause.message || "Finance data validation failed.");
        }
      })
      .finally(() => { if (active) setBusy(false); });
    return () => { active = false; controller.abort(); };
  }, [rows, columns]);

  return (
    <section className="fdh-panel" aria-label="Finance data health">
      <div className="fdh-heading">
        <div>
          <span className="fdh-kicker">FINANCE DATA HEALTH</span>
          <h3>Check the data before analysis.</h3>
          <p>Local checks for market-data structure, duplicate observations, OHLC consistency and stale prices. No records are uploaded to a cloud service.</p>
        </div>
        <span className="fdh-mark"><ShieldCheck size={18}/></span>
      </div>
      {busy && <div className="fdh-status"><RefreshCw className="fdh-spin" size={14}/> Checking the active worksheet…</div>}
      {error && <div className="fdh-error" role="alert"><AlertCircle size={15}/>{error}</div>}
      {report && !report.applicable && <div className="fdh-status"><ShieldCheck size={15}/>{report.message} The general workbook and field diagnostics remain available.</div>}
      {report?.applicable && (
        <>
          <div className="fdh-summary">
            <div><span>OBSERVATIONS</span><strong>{report.dataset.rows.toLocaleString("en-IN")}</strong></div>
            <div><span>SECURITIES</span><strong>{report.market_data.metrics.tickers.toLocaleString("en-IN")}</strong></div>
            <div><span>ERRORS</span><strong>{report.market_data.error_count}</strong></div>
            <div><span>WARNINGS</span><strong>{report.market_data.warning_count + report.stale_prices.warning_count}</strong></div>
          </div>
          <div className={"fdh-verdict " + (report.market_data.valid ? "is-valid" : "has-errors")}>
            {report.market_data.valid ? <CheckCircle2 size={15}/> : <AlertTriangle size={15}/>}
            <span>{report.market_data.valid ? "No blocking market-data structure errors detected." : "Review the blocking data-quality errors before relying on downstream calculations."}</span>
          </div>
          {[...report.market_data.issues, ...report.stale_prices.issues].length > 0 ? (
            <ul className="fdh-issues">
              {[...report.market_data.issues, ...report.stale_prices.issues].map((issue, index) => (
                <li key={issue.code + index} className={"fdh-issue-" + issue.severity}>
                  {issue.severity === "error" ? <AlertCircle size={14}/> : <AlertTriangle size={14}/>}
                  <span><strong>{issue.code.replaceAll("_", " ")}</strong><small>{issue.message}{issue.rows?.length ? " Example row positions: " + issue.rows.slice(0, 8).map((row) => row + 1).join(", ") + "." : ""}</small></span>
                </li>
              ))}
            </ul>
          ) : <p className="fdh-clean">No issues were detected by the enabled checks.</p>}
          <p className="fdh-footnote">Checks are screening signals, not certification of data accuracy. Trading-calendar checks require an explicitly selected exchange calendar. Price adjustment verification is not yet included.</p>
        </>
      )}
    </section>
  );
}
