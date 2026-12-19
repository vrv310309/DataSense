import { useEffect, useMemo, useState } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, RefreshCw, ShieldCheck } from "lucide-react";
import "../finance-data-health.css";

const API = import.meta.env.VITE_DATASENSE_API_URL || "";
const MAX_ROWS = 50000;
const MAX_COLUMNS = 250;

// Mirrors backend/datasense_api/finance/columns.py (keep the two in sync).
const CANONICAL = {
  ticker: "ticker", symbol: "ticker", tickersymbol: "ticker", secid: "ticker",
  date: "date", tradedate: "date", pricedate: "date", asofdate: "date",
  close: "close", closeprice: "close", closingprice: "close",
  open: "open", openprice: "open", high: "high", highprice: "high", low: "low", lowprice: "low",
  volume: "volume", vol: "volume",
  adjclose: "adjusted_close", adjustedclose: "adjusted_close", adjclosingprice: "adjusted_close",
  return: "return", returns: "returns", dailyreturn: "return", dailyreturns: "returns",
};
const canonical = (name) => CANONICAL[String(name).toLowerCase().replace(/[^a-z0-9]/g, "")] || null;

export default function FinanceDataHealthPanel({ rows = [], columns = [], date1904 = false }) {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Decide locally whether this worksheet looks like market data, and which columns the checks need.
  // Nothing is sent to the API unless ticker, date and close columns are present.
  const plan = useMemo(() => {
    const picked = [];
    const seen = new Set();
    columns.forEach((column) => {
      const canon = canonical(column);
      if (canon && !seen.has(canon)) { seen.add(canon); picked.push(column); }
    });
    return { applicable: ["ticker", "date", "close"].every((key) => seen.has(key)), picked };
  }, [columns]);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setReport(null);
    setError("");
    setBusy(false);
    if (!rows.length || !plan.applicable) return () => controller.abort();
    if (rows.length > MAX_ROWS || columns.length > MAX_COLUMNS) {
      setError("Data health is limited to 50,000 rows and 250 columns per request. The full dataset was not partially validated.");
      return () => controller.abort();
    }
    // Debounce so rapid tab or edit changes do not trigger repeated large requests.
    const timer = window.setTimeout(() => {
      setBusy(true);
      const records = rows.map((row) => Object.fromEntries(plan.picked.map((column) => [column, row[column] ?? null])));
      fetch(API + "/api/finance/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ records, date1904 }),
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
    }, 250);
    return () => { active = false; window.clearTimeout(timer); controller.abort(); };
  }, [rows, columns, plan, date1904]);

  const issues = report?.applicable ? [...report.market_data.issues, ...report.stale_prices.issues] : [];
  const notes = report?.date_notes || [];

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
      {rows.length > 0 && !plan.applicable && <div className="fdh-status"><ShieldCheck size={15}/>Market-data checks need ticker, date and close columns (headers such as Ticker, Trade Date or Close Price are recognised). This worksheet does not have them, so nothing was sent for checking. The general workbook and field diagnostics remain available.</div>}
      {busy && <div className="fdh-status"><RefreshCw className="fdh-spin" size={14}/> Checking the active worksheet…</div>}
      {error && <div className="fdh-error" role="alert"><AlertCircle size={15}/>{error}</div>}
      {report?.applicable && (
        <>
          <div className="fdh-summary">
            <div><span>OBSERVATIONS</span><strong>{report.dataset.rows.toLocaleString("en-IN")}</strong></div>
            <div><span>SECURITIES</span><strong>{report.market_data.metrics.tickers.toLocaleString("en-IN")}</strong></div>
            <div><span>ERRORS</span><strong>{report.market_data.error_count}</strong></div>
            <div><span>WARNINGS</span><strong>{report.market_data.warning_count + report.stale_prices.warning_count + notes.filter((n) => n.severity === "warning").length}</strong></div>
          </div>
          <div className={"fdh-verdict " + (report.market_data.valid ? "is-valid" : "has-errors")}>
            {report.market_data.valid ? <CheckCircle2 size={15}/> : <AlertTriangle size={15}/>}
            <span>{report.market_data.valid ? "No blocking market-data structure errors detected." : "Review the blocking data-quality errors before relying on downstream calculations."}</span>
          </div>
          {notes.length > 0 && (
            <ul className="fdh-issues">
              {notes.map((note, index) => (
                <li key={note.code + index} className={"fdh-issue-" + (note.severity === "info" ? "warning" : note.severity)}>
                  <AlertTriangle size={14}/>
                  <span><strong>{note.code.replaceAll("_", " ")}</strong><small>{note.message}</small></span>
                </li>
              ))}
            </ul>
          )}
          {issues.length > 0 ? (
            <ul className="fdh-issues">
              {issues.map((issue, index) => (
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
