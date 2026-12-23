import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Papa from "papaparse";
import * as XLSX from "xlsx";
import {
  Activity, ArrowRight, BarChart3, Check, Download,
  FileCheck2, FileSpreadsheet, FileUp, FolderOpen, LayoutDashboard,
  Search, ShieldCheck, Table2, X, Menu, ArrowUpRight, Database,
  Filter, Layers3, LockKeyhole, Undo2, Redo2, Save,
} from "lucide-react";
import WorkbookAuditPanel from "./components/WorkbookAuditPanel.jsx";
import FormulaAuditPanel from "./components/FormulaAuditPanel.jsx";
import FinanceDataHealthPanel from "./components/FinanceDataHealthPanel.jsx";
import WorkbookGrid from "./components/WorkbookGrid.jsx";
import ObservatoryBackdrop from "./components/ObservatoryBackdrop.jsx";

const SAMPLE_SHEETS = [
  {
    name: "Income Statement",
    rows: [
      { Metric: "Revenue", "FY2023A": 1250, "FY2024A": 1418, "FY2025E": 1586, Unit: "USD mm" },
      { Metric: "Cost of revenue", "FY2023A": -438, "FY2024A": -489, "FY2025E": -540, Unit: "USD mm" },
      { Metric: "Gross profit", "FY2023A": 812, "FY2024A": 929, "FY2025E": 1046, Unit: "USD mm" },
      { Metric: "Gross margin", "FY2023A": 64.96, "FY2024A": 65.51, "FY2025E": 65.95, Unit: "%" },
      { Metric: "Research & development", "FY2023A": -146, "FY2024A": -162, "FY2025E": -178, Unit: "USD mm" },
      { Metric: "Sales & marketing", "FY2023A": -218, "FY2024A": -238, "FY2025E": -261, Unit: "USD mm" },
      { Metric: "General & administrative", "FY2023A": -102, "FY2024A": -111, "FY2025E": -120, Unit: "USD mm" },
      { Metric: "EBITDA", "FY2023A": 346, "FY2024A": 418, "FY2025E": 487, Unit: "USD mm" },
      { Metric: "EBITDA margin", "FY2023A": 27.68, "FY2024A": 29.48, "FY2025E": 30.71, Unit: "%" },
      { Metric: "Depreciation & amortisation", "FY2023A": -68, "FY2024A": -74, "FY2025E": -81, Unit: "USD mm" },
      { Metric: "Operating income", "FY2023A": 278, "FY2024A": 344, "FY2025E": 406, Unit: "USD mm" },
      { Metric: "Net income", "FY2023A": 192, "FY2024A": 236, "FY2025E": 281, Unit: "USD mm" },
    ],
  },
  {
    name: "Balance Sheet",
    rows: [
      { Metric: "Cash & equivalents", "FY2023A": 320, "FY2024A": 386, "FY2025E": 442, Unit: "USD mm" },
      { Metric: "Accounts receivable", "FY2023A": 184, "FY2024A": 206, "FY2025E": 228, Unit: "USD mm" },
      { Metric: "Inventory", "FY2023A": 96, "FY2024A": 104, "FY2025E": 116, Unit: "USD mm" },
      { Metric: "Other current assets", "FY2023A": 42, "FY2024A": 48, "FY2025E": 53, Unit: "USD mm" },
      { Metric: "Total current assets", "FY2023A": 642, "FY2024A": 744, "FY2025E": 839, Unit: "USD mm" },
      { Metric: "PP&E", "FY2023A": 410, "FY2024A": 448, "FY2025E": 486, Unit: "USD mm" },
      { Metric: "Total assets", "FY2023A": 1258, "FY2024A": 1394, "FY2025E": 1535, Unit: "USD mm" },
      { Metric: "Total debt", "FY2023A": 298, "FY2024A": 276, "FY2025E": 248, Unit: "USD mm" },
      { Metric: "Total liabilities", "FY2023A": 612, "FY2024A": 640, "FY2025E": 668, Unit: "USD mm" },
      { Metric: "Shareholders' equity", "FY2023A": 646, "FY2024A": 754, "FY2025E": 867, Unit: "USD mm" },
    ],
  },
  {
    name: "Cash Flow",
    rows: [
      { Metric: "Net income", "FY2023A": 192, "FY2024A": 236, "FY2025E": 281, Unit: "USD mm" },
      { Metric: "D&A", "FY2023A": 68, "FY2024A": 74, "FY2025E": 81, Unit: "USD mm" },
      { Metric: "Change in working capital", "FY2023A": -24, "FY2024A": -31, "FY2025E": -35, Unit: "USD mm" },
      { Metric: "Operating cash flow", "FY2023A": 236, "FY2024A": 279, "FY2025E": 327, Unit: "USD mm" },
      { Metric: "Capital expenditure", "FY2023A": -92, "FY2024A": -103, "FY2025E": -116, Unit: "USD mm" },
      { Metric: "Free cash flow", "FY2023A": 144, "FY2024A": 176, "FY2025E": 211, Unit: "USD mm" },
      { Metric: "FCF conversion", "FY2023A": 75, "FY2024A": 75, "FY2025E": 75, Unit: "%" },
    ],
  },
];

const fmt = (value) => new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(value);
const bytes = (size) => size < 1024 * 1024 ? (size / 1024).toFixed(0) + " KB" : (size / 1024 / 1024).toFixed(2) + " MB";

function uniqueHeaders(headerRow, columnCount) {
  const used = new Set();
  return Array.from({ length: columnCount }, (_, index) => {
    const raw = headerRow[index];
    let base = raw == null || String(raw).trim() === "" ? "Column " + (index + 1) : String(raw);
    // "__proto__" as an object key would vanish into the prototype instead
    // of holding the column's values, so rename it visibly.
    if (base === "__proto__") base = "__proto__ (renamed)";
    let name = base;
    let suffix = 1;
    while (used.has(name)) {
      name = base + "_" + suffix;
      suffix += 1;
    }
    used.add(name);
    return name;
  });
}

// Neutralise spreadsheet formula injection in exported CSV: a text cell
// starting with =, +, - or @ (optionally after tab/CR/space) would be
// executed as a formula when the file is opened in a spreadsheet app.
function escapeCsvCell(value) {
  return typeof value === "string" && /^[\t\r ]*[=+\-@]/.test(value) ? "'" + value : value;
}

const MAX_BROWSER_MB = Number(import.meta.env.VITE_DATASENSE_MAX_UPLOAD_MB || 30);

async function parseWorkbook(file) {
  if (file.size > MAX_BROWSER_MB * 1024 * 1024) throw new Error("This preview supports files up to " + MAX_BROWSER_MB + " MiB. Set VITE_DATASENSE_MAX_UPLOAD_MB to raise it (large workbooks need a lot of browser memory).");
  const extension = file.name.split(".").pop()?.toLowerCase();
  if (extension === "csv") {
    // Parse as a matrix (not header:true) so duplicate/"__proto__" headers
    // survive via uniqueHeaders and a header-only file keeps its columns.
    const matrix = await new Promise((resolve, reject) => Papa.parse(file, {
      header: false, dynamicTyping: true, skipEmptyLines: true,
      complete: (result) => result.errors.length ? reject(new Error(result.errors[0].message)) : resolve(result.data),
      error: reject,
    }));
    const headerRow = matrix[0] || [];
    const columnCount = matrix.reduce((max, values) => Math.max(max, values.length), headerRow.length);
    const columns = uniqueHeaders(headerRow, columnCount);
    const rows = matrix.slice(1).map((values) => {
      const row = {};
      columns.forEach((column, index) => { row[column] = values[index] ?? null; });
      return row;
    });
    return [{
      name: "Data", rows, columns, format: "csv",
      rowNumbers: rows.map((_, index) => index + 2),
      columnNumbers: columns.map((_, index) => index + 1),
      formulaCells: [], numberFormats: {},
    }];
  }
  if (["xlsx", "xls", "xlsm", "xltx", "xltm"].includes(extension)) {
    const buffer = await file.arrayBuffer();
    const workbook = XLSX.read(buffer, { type: "array", cellDates: false, bookVBA: extension === "xlsm", cellFormula: true, cellNF: true });
    const date1904 = Boolean(workbook.Workbook?.WBProps?.date1904);
    return workbook.SheetNames.map((name) => {
      const worksheet = workbook.Sheets[name];
      const range = worksheet["!ref"] ? XLSX.utils.decode_range(worksheet["!ref"]) : { s: { r: 0, c: 0 }, e: { r: 0, c: 0 } };
      const matrix = XLSX.utils.sheet_to_json(worksheet, { header: 1, defval: null, raw: true, blankrows: true });
      const columnCount = Math.max(0, range.e.c - range.s.c + 1);
      const columns = uniqueHeaders(matrix[0] || [], columnCount);
      const rows = matrix.slice(1).map((values) => {
        const row = {};
        columns.forEach((column, index) => { row[column] = values[index] ?? null; });
        return row;
      });
      const formulaSet = new Set();
      const lockedSet = new Set();
      const formulaInventory = [];
      const cachedErrors = [];
      let formulaCount = 0;
      let cachedErrorCount = 0;
      const numberFormats = {};
      Object.keys(worksheet).forEach((address) => {
        if (address.startsWith("!")) return;
        const cell = worksheet[address];
        const coordinate = XLSX.utils.decode_cell(address);
        const rowIndex = coordinate.r - range.s.r - 1;
        const columnIndex = coordinate.c - range.s.c;
        if (rowIndex >= 0 && columnIndex >= 0 && cell?.z) {
          numberFormats[rowIndex + ":" + columnIndex] = cell.z;
        }
        if (cell?.f) {
          formulaCount += 1;
          if (formulaInventory.length < 500) {
            formulaInventory.push({
              cell: address,
              formula: "=" + String(cell.f),
              cachedValue: cell.w ?? cell.v ?? null,
              hasCachedValue: cell.v !== undefined && cell.v !== null,
              isCachedError: cell.t === "e",
              formulaRange: typeof cell.F === "string" ? cell.F : null,
            });
          }
          if (rowIndex >= 0 && columnIndex >= 0) {
            formulaSet.add(rowIndex + ":" + columnIndex);
            lockedSet.add(rowIndex + ":" + columnIndex);
          }
        }
        if (cell?.t === "e") {
          cachedErrorCount += 1;
          if (cachedErrors.length < 100) {
            cachedErrors.push({
              cell: address,
              value: cell.w ?? String(cell.v ?? "Excel error"),
              hasFormula: Boolean(cell.f),
            });
          }
        }
        // SheetJS exposes array-formula ranges on cell.F. Protect every
        // populated data cell in that range, including non-anchor spill cells.
        if (typeof cell?.F === "string") {
          try {
            const formulaRange = XLSX.utils.decode_range(cell.F);
            const firstRow = Math.max(formulaRange.s.r, range.s.r + 1);
            const lastRow = Math.min(formulaRange.e.r, range.e.r);
            const firstColumn = Math.max(formulaRange.s.c, range.s.c);
            const lastColumn = Math.min(formulaRange.e.c, range.e.c);
            for (let row = firstRow; row <= lastRow; row += 1) {
              for (let column = firstColumn; column <= lastColumn; column += 1) {
                const key = (row - range.s.r - 1) + ":" + (column - range.s.c);
                formulaSet.add(key);
                lockedSet.add(key);
              }
            }
          } catch { /* An invalid formula range stays protected at its anchor. */ }
        }
      });
      // A merged range can only be edited through its top-left anchor.
      (worksheet["!merges"] || []).forEach((merge) => {
        const firstRow = Math.max(merge.s.r, range.s.r + 1);
        const lastRow = Math.min(merge.e.r, range.e.r);
        const firstColumn = Math.max(merge.s.c, range.s.c);
        const lastColumn = Math.min(merge.e.c, range.e.c);
        for (let row = firstRow; row <= lastRow; row += 1) {
          for (let column = firstColumn; column <= lastColumn; column += 1) {
            if (row === merge.s.r && column === merge.s.c) continue;
            lockedSet.add((row - range.s.r - 1) + ":" + (column - range.s.c));
          }
        }
      });
      return {
        name, rows, columns, format: extension,
        rowNumbers: rows.map((_, index) => range.s.r + index + 2),
        columnNumbers: columns.map((_, index) => range.s.c + index + 1),
        formulaCells: Array.from(formulaSet),
        lockedCells: Array.from(lockedSet),
        formulaCount,
        formulaInventory,
        formulaInventoryComplete: formulaCount <= formulaInventory.length,
        cachedErrorCount,
        cachedErrors,
        numberFormats, date1904,
      };
    });
  }
  throw new Error("Choose a CSV or Excel workbook.");
}

function App() {
  const [page, setPage] = useState("overview");
  const [dataset, setDataset] = useState(null);
  const [datasetId, setDatasetId] = useState(0);
  const [engineStatus, setEngineStatus] = useState("checking");
  const [activeSheet, setActiveSheet] = useState("");
  const [tab, setTab] = useState("grid");
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [history, setHistory] = useState({ past: [], future: [] });
  const [pendingNavigation, setPendingNavigation] = useState(null);
  const navigationSequence = useRef(0);
  const inputRef = useRef(null);

  const currentSheet = dataset?.sheets?.find((sheet) => sheet.name === activeSheet) || null;
  const rows = currentSheet?.rows || [];
  const columns = useMemo(() => currentSheet?.columns || (rows.length ? Object.keys(rows[0]) : []), [currentSheet, rows]);
  const metrics = useMemo(() => {
    if (!rows.length || !columns.length) return { missing: 0, duplicates: 0, numeric: 0, completeness: 100 };
    const total = rows.length * columns.length;
    const missing = rows.reduce((sum, row) => sum + columns.filter((column) => row[column] === null || row[column] === undefined || row[column] === "").length, 0);
    const duplicates = rows.length - new Set(rows.map((row) => JSON.stringify(row))).size;
    const numeric = columns.filter((column) => rows.some((row) => typeof row[column] === "number" && Number.isFinite(row[column]))).length;
    return { missing, duplicates, numeric, completeness: Math.round((1 - missing / total) * 100) };
  }, [rows, columns]);
  // Basic sheet check only: completeness, exact duplicates and cached
  // formula errors in the active sheet. It is not a full audit verdict.
  const sheetErrorCount = useMemo(() => {
    const errorValues = new Set(["#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!", "#NULL!"]);
    const scanned = rows.reduce((sum, row) => sum + columns.filter((column) => errorValues.has(row[column])).length, 0);
    return Math.max(currentSheet?.cachedErrorCount || 0, scanned);
  }, [rows, columns, currentSheet]);
  const workbookSignal = !dataset
    ? "READY TO ANALYSE"
    : sheetErrorCount > 0 ? "FORMULA ERRORS"
    : metrics.completeness >= 98 && metrics.duplicates === 0 ? "NO GAPS OR DUPES"
    : metrics.completeness >= 90 ? "REVIEW SIGNAL" : "NOISY INPUT";
  const formulaTotal = useMemo(() => dataset?.sheets?.reduce((sum, sheet) => sum + (sheet.formulaCount || 0), 0) || 0, [dataset]);
  const pendingEdits = dataset?.edits?.length || 0;
  const engineLabel = engineStatus === "ready" ? "READY" : engineStatus === "offline" ? "API OFFLINE" : "CHECKING…";

  const confirmDiscardEdits = useCallback(() => {
    if (!pendingEdits) return true;
    return window.confirm(
      "You have " + pendingEdits + " unsaved cell edit" + (pendingEdits === 1 ? "" : "s") +
      " in this session. Discard them and continue?"
    );
  }, [pendingEdits]);

  useEffect(() => {
    const controller = new AbortController();
    const base = import.meta.env.VITE_DATASENSE_API_URL || "";
    fetch(base + "/api/health", { signal: controller.signal })
      .then((response) => setEngineStatus(response.ok ? "ready" : "offline"))
      .catch(() => { if (!controller.signal.aborted) setEngineStatus("offline"); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!pendingEdits) return undefined;
    const onBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [pendingEdits]);

  const openSample = useCallback(() => {
    if (!confirmDiscardEdits()) return;
    const sheets = SAMPLE_SHEETS.map((sheet) => {
      const rows = sheet.rows.map((row) => ({ ...row }));
      const columns = Object.keys(rows[0] || {});
      return {
        name: sheet.name, rows, columns,
        originalRows: rows.map((row) => ({ ...row })),
        rowNumbers: rows.map((_, index) => index + 2),
        columnNumbers: columns.map((_, index) => index + 1),
        formulaCells: [], format: "sample",
      };
    });
    setDatasetId((current) => current + 1);
    setDataset({
      name: "Illustrative three-statement model.xlsx",
      sourceFile: null, fileSize: null, format: "sample", edits: [], sheets,
    });
    setHistory({ past: [], future: [] });
    setActiveSheet("Income Statement");
    setPage("workbooks");
    setTab("grid");
    setQuery("");
    setError("");
  }, [confirmDiscardEdits]);

  const importFile = useCallback(async (file) => {
    if (!file) return;
    if (!confirmDiscardEdits()) {
      if (inputRef.current) inputRef.current.value = "";
      return;
    }
    setBusy(true);
    setError("");
    try {
      const parsedSheets = await parseWorkbook(file);
      if (!parsedSheets.length) throw new Error("This file does not contain any worksheets.");
      const sheets = parsedSheets.map((sheet) => ({
        ...sheet,
        originalRows: sheet.rows.map((row) => ({ ...row })),
      }));
      const first = sheets.find((sheet) => sheet.rows.length) || sheets[0];
      const extension = file.name.split(".").pop()?.toLowerCase();
      setDatasetId((current) => current + 1);
      setDataset({ name: file.name, sourceFile: file, fileSize: file.size, format: extension, edits: [], sheets });
      setHistory({ past: [], future: [] });
      setActiveSheet(first.name);
      setPage("workbooks");
      setTab("grid");
      setQuery("");
    } catch (cause) {
      setError(cause?.message || "The workbook could not be opened.");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }, [confirmDiscardEdits]);

  const selectSheet = useCallback((name) => {
    if (!dataset?.sheets?.some((sheet) => sheet.name === name)) return;
    setPendingNavigation(null);
    setActiveSheet(name);
    setTab("grid");
    setQuery("");
  }, [dataset]);

  const navigateToAuditCell = useCallback((sheet, cell) => {
    if (!dataset?.sheets?.some((item) => item.name === sheet)) return;
    navigationSequence.current += 1;
    setPendingNavigation({ sheet, cell, token: navigationSequence.current });
    setActiveSheet(sheet);
    setTab("grid");
    setQuery("");
  }, [dataset]);

  const applyCellChanges = useCallback((changes) => {
    const sheet = dataset?.sheets?.find((item) => item.name === activeSheet);
    if (!sheet) return;
    const locked = new Set(sheet.lockedCells || sheet.formulaCells || []);
    const operationChanges = changes.flatMap((change) => {
      const columnIndex = sheet.columns.indexOf(change.column);
      if (columnIndex < 0 || locked.has(change.rowIndex + ":" + columnIndex)) return [];
      const before = sheet.rows[change.rowIndex]?.[change.column];
      if (Object.is(before, change.value)) return [];
      const sourceRow = sheet.rowNumbers?.[change.rowIndex];
      const sourceColumn = sheet.columnNumbers?.[columnIndex];
      const cellRef = sourceRow && sourceColumn
        ? XLSX.utils.encode_cell({ r: sourceRow - 1, c: sourceColumn - 1 })
        : null;
      return [{
        rowIndex: change.rowIndex,
        column: change.column,
        before,
        after: change.value,
        originalValue: sheet.originalRows?.[change.rowIndex]?.[change.column] ?? null,
        cell: cellRef,
      }];
    });
    if (!operationChanges.length) return;
    const operation = { sheetName: activeSheet, changes: operationChanges };
    setDataset((current) => {
      if (!current) return current;
      const nextSheets = current.sheets.map((item) => {
        if (item.name !== activeSheet) return item;
        const rows = item.rows.map((row) => ({ ...row }));
        operationChanges.forEach((change) => {
          rows[change.rowIndex] = { ...rows[change.rowIndex], [change.column]: change.after };
        });
        return { ...item, rows };
      });
      const edits = new Map((current.edits || []).map((edit) => [edit.sheet + "!" + edit.cell, edit]));
      operationChanges.forEach((change) => {
        if (!change.cell) return;
        const key = activeSheet + "!" + change.cell;
        if (Object.is(change.after, change.originalValue)) edits.delete(key);
        else edits.set(key, { sheet: activeSheet, cell: change.cell, value: change.after });
      });
      return { ...current, sheets: nextSheets, edits: Array.from(edits.values()) };
    });
    setHistory((current) => ({
      past: [...current.past, operation].slice(-100),
      future: [],
    }));
  }, [activeSheet, dataset]);

  const applyHistoryOperation = useCallback((operation, valueKey) => {
    setDataset((current) => {
      if (!current) return current;
      const nextSheets = current.sheets.map((sheet) => {
        if (sheet.name !== operation.sheetName) return sheet;
        const rows = sheet.rows.map((row) => ({ ...row }));
        operation.changes.forEach((change) => {
          rows[change.rowIndex] = { ...rows[change.rowIndex], [change.column]: change[valueKey] };
        });
        return { ...sheet, rows };
      });
      const edits = new Map((current.edits || []).map((edit) => [edit.sheet + "!" + edit.cell, edit]));
      operation.changes.forEach((change) => {
        if (!change.cell) return;
        const key = operation.sheetName + "!" + change.cell;
        const value = change[valueKey];
        if (Object.is(value, change.originalValue)) edits.delete(key);
        else edits.set(key, { sheet: operation.sheetName, cell: change.cell, value });
      });
      return { ...current, sheets: nextSheets, edits: Array.from(edits.values()) };
    });
  }, []);

  const undo = useCallback(() => {
    const operation = history.past[history.past.length - 1];
    if (!operation) return;
    applyHistoryOperation(operation, "before");
    setHistory((current) => ({
      past: current.past.slice(0, -1),
      future: [operation, ...current.future],
    }));
  }, [history, applyHistoryOperation]);

  const redo = useCallback(() => {
    const operation = history.future[0];
    if (!operation) return;
    applyHistoryOperation(operation, "after");
    setHistory((current) => ({
      past: [...current.past, operation].slice(-100),
      future: current.future.slice(1),
    }));
  }, [history, applyHistoryOperation]);

  const exportCsv = useCallback(() => {
    if (!columns.length) return;
    const csv = Papa.unparse({
      fields: columns.map(escapeCsvCell),
      data: rows.map((row) => columns.map((column) => escapeCsvCell(row[column]))),
    });
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = dataset.name.replace(/\.[^.]+$/, "") + "-" + activeSheet.replace(/[^a-z0-9]+/gi, "-") + ".csv";
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, [rows, columns, dataset, activeSheet]);

  const exportWorkbook = useCallback(async () => {
    if (!dataset?.sourceFile || !dataset.edits?.length || busy) return;
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      body.append("file", dataset.sourceFile, dataset.sourceFile.name);
      body.append("changes", JSON.stringify(dataset.edits));
      const base = import.meta.env.VITE_DATASENSE_API_URL || "";
      const response = await fetch(base + "/api/workbooks/export", { method: "POST", body });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || ("Workbook export failed (" + response.status + ")."));
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      const extension = dataset.name.includes(".") ? dataset.name.slice(dataset.name.lastIndexOf(".")) : ".xlsx";
      const stem = dataset.name.slice(0, dataset.name.length - extension.length);
      anchor.href = url;
      anchor.download = stem + "-edited" + extension;
      anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (cause) {
      setError(cause?.message?.includes("fetch")
        ? "The local DataSense engine is not running. Start it with npm run api from the frontend directory."
        : cause?.message || "The workbook could not be exported.");
    } finally {
      setBusy(false);
    }
  }, [dataset, busy]);

  const closeWorkbook = () => {
    if (!confirmDiscardEdits()) return;
    setDatasetId((current) => current + 1);
    setDataset(null);
    setPendingNavigation(null);
    setHistory({ past: [], future: [] });
    setActiveSheet("");
    setQuery("");
    setPage("overview");
    setTab("grid");
  };

  useEffect(() => {
    const onKeyDown = (event) => {
      const isEditingText = ["INPUT", "TEXTAREA"].includes(event.target?.tagName) || event.target?.isContentEditable;
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "o") {
        event.preventDefault();
        inputRef.current?.click();
      }
      if (!isEditingText && (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
        event.preventDefault();
        if (event.shiftKey) redo(); else undo();
      }
      if (!isEditingText && (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "y") {
        event.preventDefault();
        redo();
      }
      if (!isEditingText && event.key === "/" && dataset) {
        event.preventDefault();
        setPage("workbooks");
        requestAnimationFrame(() => document.getElementById("ds-global-search")?.focus());
      }
      if (event.key === "Escape") setSidebarOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [undo, redo, dataset]);

  const navButton = (id, icon, label, disabled = false) => (
    <button
      key={id}
      className={"ds-nav-item " + (page === id ? "active" : "") + (disabled ? " disabled" : "")}
      onClick={() => { if (!disabled) { setPage(id); setSidebarOpen(false); } }}
      disabled={disabled}
      title={disabled ? label + " — planned" : label}
    >
      {icon}<span>{label}</span>{disabled && <small>SOON</small>}
    </button>
  );

  const uploadControl = () => (
    <button className="ds-button ds-button-primary" onClick={() => inputRef.current?.click()} disabled={busy}>
      <FileUp size={16}/>{busy ? "Opening…" : "Import workbook"}
    </button>
  );

  return (
    <div className="ds-app">
      <aside className={"ds-sidebar " + (sidebarOpen ? "open" : "")}>
        <div className="ds-brand">
          <div className="ds-brand-symbol"><img src="/datasense-mark.svg" alt="" /></div>
          <div><strong>DataSense</strong><small>FINANCIAL WORKBENCH</small></div>
          <button className="ds-sidebar-close" onClick={() => setSidebarOpen(false)} aria-label="Close navigation"><X size={17}/></button>
        </div>

        <div className="ds-nav-group">
          <div className="ds-nav-label">WORKSPACE</div>
          {navButton("overview", <LayoutDashboard size={17}/>, "Overview")}
          {navButton("workbooks", <FileSpreadsheet size={17}/>, "Workbooks")}
        </div>
        <div className="ds-nav-group">
          <div className="ds-nav-label">ANALYSIS</div>
          {navButton("reconciliation", <Layers3 size={17}/>, "Reconciliation", true)}
          {navButton("banking", <BarChart3 size={17}/>, "Banking models", true)}
          {navButton("quant", <Activity size={17}/>, "Quant research", true)}
        </div>

        <div className="ds-sidebar-divider"/>
        <div className="ds-sidebar-section">
          <div className="ds-nav-label">OPEN WORKBOOK</div>
          {dataset ? (
            <button className="ds-open-file" onClick={() => { setPage("workbooks"); setSidebarOpen(false); }}>
              <span className="ds-open-file-icon"><FileSpreadsheet size={15}/></span>
              <span><strong>{dataset.name}</strong><small>{dataset.sheets.length} sheets · local session</small></span>
            </button>
          ) : (
            <div className="ds-sidebar-empty"><FolderOpen size={16}/><span>No workbook open</span></div>
          )}
        </div>

        <div className="ds-sidebar-bottom">
          <div className="ds-local-card">
            <div className="ds-local-title"><span className="ds-status-dot"/> LOCAL ENVIRONMENT</div>
            <strong>Your files stay on this device.</strong>
            <span>Core workbook preview requires no cloud account or AI.</span>
          </div>
          <div className="ds-sidebar-meta"><span>DATASENSE</span><span>0.2 / WORKBENCH</span></div>
        </div>
      </aside>

      <div className="ds-main">
        <header className="ds-topbar">
          <div className="ds-topbar-left">
            <button className="ds-mobile-menu" onClick={() => setSidebarOpen((value) => !value)} aria-label="Open navigation"><Menu size={19}/></button>
            <div className="ds-breadcrumb"><span>DATASENSE</span><b>/</b><strong>{page === "overview" ? "Overview" : "Workbooks"}</strong>{dataset && page === "workbooks" && <><b>/</b><span className="ds-breadcrumb-file">{dataset.name}</span></>}</div>
          </div>
          <div className="ds-topbar-actions">
            <div className="ds-local-pill"><ShieldCheck size={14}/><span>LOCAL MODE</span></div>
            <button className="ds-icon-button" title="Focus workbook search (/)" onClick={() => { setPage("workbooks"); requestAnimationFrame(() => document.getElementById("ds-global-search")?.focus()); }} disabled={!dataset}><Search size={17}/></button>
            {uploadControl()}
          </div>
        </header>

        <main className="ds-content">
          {page === "overview" && (
            <section className="ds-overview ds-overview-observatory">
              <section
                className="ds-observatory-hero"
                aria-labelledby="ds-observatory-title"
                onDragOver={(event) => event.preventDefault()}
                onDrop={(event) => { event.preventDefault(); importFile(event.dataTransfer.files?.[0]); }}
              >
                <div className="ds-observatory-scene" aria-hidden="true">
                  <ObservatoryBackdrop />
                  <div className="ds-scene-coordinate">23°01′N <i/> 72°34′E</div>
                  <div className="ds-scene-caption"><span>THE DATA OBSERVATORY</span><span>LOCAL / PRIVATE / PRECISE</span></div>
                </div>
                <div className="ds-observatory-copy">
                  <div className="ds-eyebrow ds-hero-eyebrow"><span/> LOCAL-FIRST FINANCIAL OBSERVATORY</div>
                  <h1 id="ds-observatory-title">Look closer.<br/><em>Find what matters.</em></h1>
                  <p>A focused workbench for financial models, market data and investment research. Inspect the workbook, follow the evidence, and keep your files on your device.</p>
                  <div className="ds-hero-actions">
                    {uploadControl()}
                    <button className="ds-button ds-button-outline" onClick={openSample}>Explore sample model <ArrowRight size={15}/></button>
                  </div>
                  <div className="ds-hero-assurance">
                    <span><ShieldCheck size={12}/></span>
                    <b>LOCAL BY DEFAULT</b><i/>
                    <b>NO CLOUD UPLOAD</b><i/>
                    <b>AI OPTIONAL</b>
                  </div>
                </div>
                <div className="ds-hero-index" aria-hidden="true"><strong>01</strong><small>DATA<br/>OBSERVATORY</small></div>
                <div className="ds-hero-bottomline"><span>ANALYSE · RECONCILE · DECIDE</span><span>DRAG A WORKBOOK ANYWHERE INTO THIS SCENE</span></div>
              </section>

              {error && <div className="ds-error" role="alert">{error}</div>}

              <div className="ds-section-heading ds-observatory-section-heading">
                <div><span>THE WORKBENCH</span><h2>Built around the work.</h2></div>
                <span>LOCAL TOOLS / FINANCIAL DATA</span>
              </div>
              <div className="ds-tools-grid ds-observatory-tools">
                <article className="ds-tool-card ready">
                  <div className="ds-tool-icon"><Table2 size={18}/></div>
                  <div className="ds-tool-state">AVAILABLE</div>
                  <h3>Workbook intelligence</h3>
                  <p>Inspect sheets, profile fields, filter records and edit safely in a virtualized workbook grid.</p>
                  <span>CSV · EXCEL · MULTI-SHEET</span>
                </article>
                <article className="ds-tool-card ready">
                  <div className="ds-tool-icon"><FileCheck2 size={18}/></div>
                  <div className="ds-tool-state">AVAILABLE</div>
                  <h3>Formula & data integrity</h3>
                  <p>Trace formula dependencies and review workbook structure, market-data quality and date consistency.</p>
                  <span>FORMULA AUDIT · DATA HEALTH</span>
                </article>
                <article className="ds-tool-card">
                  <div className="ds-tool-icon sage"><BarChart3 size={18}/></div>
                  <div className="ds-tool-state">ROADMAP</div>
                  <h3>Research & reconciliation</h3>
                  <p>A considered foundation for valuation workflows, dataset comparison and reproducible quantitative research.</p>
                  <span>IN DEVELOPMENT</span>
                </article>
              </div>

              <div className="ds-signal-console">
                <div className="ds-signal-copy">
                  <div className="ds-card-topline"><span>02 / DECISION SIGNAL</span><span className="ds-signal-live"><i/> LOCAL ENGINE {engineLabel}</span></div>
                  <h2>Turn spreadsheet noise<br/><em>into a point of view.</em></h2>
                  <p>DataSense keeps the familiar grid, then adds the checks, context and traceability you need before a number reaches a model, memo or investment committee.</p>
                  <div className="ds-signal-pills"><span><ShieldCheck size={13}/> LOCAL BY DEFAULT</span><span><Activity size={13}/> FORMULA AWARE</span><span><LockKeyhole size={13}/> SOURCE PRESERVED</span></div>
                </div>
                <div className="ds-signal-orbit" aria-hidden="true">
                  <div className="ds-orbit orbit-one"><span/></div>
                  <div className="ds-orbit orbit-two"><span/></div>
                  <div className="ds-orbit orbit-three"><span/></div>
                  <div className="ds-orbit-core"><strong>DS</strong><small>ANALYST<br/>MODE</small></div>
                  <span className="ds-signal-coordinate coordinate-one">01 / TRACE</span>
                  <span className="ds-signal-coordinate coordinate-two">02 / CHECK</span>
                  <span className="ds-signal-coordinate coordinate-three">03 / DECIDE</span>
                </div>
              </div>
              <div className="ds-observatory-method">
                <div><span>01</span><strong>Bring the data</strong><small>Open a local workbook or CSV.</small></div>
                <i/>
                <div><span>02</span><strong>Inspect the evidence</strong><small>Profile, audit and trace the details.</small></div>
                <i/>
                <div><span>03</span><strong>Work with confidence</strong><small>Make safe edits and export a copy.</small></div>
              </div>

              <div className="ds-bottom-note">
                <div><ShieldCheck size={16}/><span><strong>Private by design.</strong> Current workbook workflows run locally. No cloud account or remote AI is required.</span></div>
                <span>DATASENSE / FINANCIAL WORKBENCH</span>
              </div>
            </section>
          )}

          {page === "workbooks" && (
            <section className="ds-workbooks">
              {!dataset ? (
                <>
                  <div className="ds-page-title-row"><div><div className="ds-eyebrow"><span/> WORKSPACE / 01</div><h1>Workbooks</h1><p>Open a workbook to inspect its structure and work with its sheets.</p></div>{uploadControl()}</div>
                  <div className="ds-empty-workbooks">
                    <div className="ds-empty-mark"><FileSpreadsheet size={27}/></div>
                    <h2>No workbook is open.</h2>
                    <p>Import a local Excel workbook or open the illustrative model to begin.</p>
                    <div><button className="ds-button ds-button-primary" onClick={() => inputRef.current?.click()}><FileUp size={16}/> Import workbook</button><button className="ds-button ds-button-light" onClick={openSample}>Open sample model</button></div>
                  </div>
                </>
              ) : (
                <>
                  <div className="ds-page-title-row ds-workbook-title-row">
                    <div><div className="ds-eyebrow"><span/> WORKBOOK / ACTIVE SESSION</div><h1>{dataset.name}</h1><p>{dataset.fileSize ? bytes(dataset.fileSize) + " · " : "Illustrative sample · "}{dataset.sheets.length} worksheets · original source remains untouched</p></div>
                    <div className="ds-title-actions">
                      <button className="ds-button ds-button-light" onClick={undo} disabled={!history.past.length} title="Undo (Ctrl+Z)"><Undo2 size={15}/> Undo</button>
                      <button className="ds-button ds-button-light" onClick={redo} disabled={!history.future.length} title="Redo (Ctrl+Y)"><Redo2 size={15}/> Redo</button>
                      <button className="ds-button ds-button-light" onClick={exportCsv} disabled={!columns.length}><Download size={15}/> Export sheet CSV</button>
                      {["xlsx", "xlsm", "xltx", "xltm"].includes(dataset.format) && (
                        <button className="ds-button ds-button-primary" onClick={exportWorkbook} disabled={!dataset.edits?.length || busy} title={dataset.edits?.length ? "Export a separate edited workbook copy" : "Edit a cell to enable workbook export"}>
                          <Save size={15}/>{busy ? "Exporting…" : "Export edited workbook"}
                        </button>
                      )}
                      <button className="ds-button ds-button-light" onClick={closeWorkbook}><X size={15}/> Close workbook</button>
                    </div>
                  </div>

                  <div className="ds-workbook-status">
                    <div><span className="ds-status-dot"/><strong>OPEN IN LOCAL SESSION</strong><span>{dataset.edits?.length || 0} pending cell edits · original file remains unchanged.</span></div>
                    <span>{activeSheet.toUpperCase()}</span>
                  </div>

                  <div className="ds-signal-rail" aria-label="Workbook signal summary">
                    <div><span className="ds-rail-label">SHEET CHECK (BASIC)</span><strong className={workbookSignal.toLowerCase().replaceAll(" ", "-")} title="Based only on active-sheet completeness, exact duplicate rows and cached formula errors — not a full audit">{workbookSignal}</strong></div>
                    <div><span className="ds-rail-label">WORKSHEETS</span><strong>{dataset.sheets.length}</strong></div>
                    <div><span className="ds-rail-label">FORMULAS FOUND</span><strong>{fmt(formulaTotal)}</strong></div>
                    <div className="ds-rail-pulse"><span className="ds-rail-label">LOCAL ENGINE</span><span className="ds-pulse-bars"><i/><i/><i/><i/></span><small>{engineLabel}</small></div>
                  </div>

                  <div className="ds-sheet-tabs" role="tablist" aria-label="Workbook worksheets">
                    {dataset.sheets.map((sheet, index) => (
                      <button key={sheet.name} role="tab" aria-selected={activeSheet === sheet.name} className={activeSheet === sheet.name ? "active" : ""} onClick={() => selectSheet(sheet.name)}>
                        <Table2 size={14}/><span>{sheet.name}</span><small>{fmt(sheet.rows.length)} rows</small>{index === 0 && <i/>}
                      </button>
                    ))}
                    <div className="ds-sheet-meta">{dataset.sheets.length} SHEETS</div>
                  </div>

                  <div className="ds-stat-row">
                    <article><span>RECORDS</span><strong>{fmt(rows.length)}</strong><small>In active worksheet</small></article>
                    <article><span>FIELDS</span><strong>{fmt(columns.length)}</strong><small>{metrics.numeric} numeric columns</small></article>
                    <article><span>COMPLETENESS</span><strong>{metrics.completeness}%</strong><small>{fmt(metrics.missing)} missing cells</small></article>
                    <article><span>DUPLICATES</span><strong>{fmt(metrics.duplicates)}</strong><small>Exact duplicate rows</small></article>
                  </div>

                  <div className="ds-data-panel">
                    <div className="ds-panel-toolbar">
                      <div className="ds-view-tabs" role="tablist" aria-label="Workbook views">
                        <button className={tab === "grid" ? "active" : ""} onClick={() => setTab("grid")}><Table2 size={14}/> Data grid</button>
                        <button className={tab === "fields" ? "active" : ""} onClick={() => setTab("fields")}><Database size={14}/> Field profile</button>
                        <button className={tab === "diagnostics" ? "active" : ""} onClick={() => setTab("diagnostics")}><FileCheck2 size={14}/> Diagnostics</button>
                      </div>
                      <div className="ds-panel-actions">
                        {tab === "grid" && <label className="ds-search"><Search size={15}/><input id="ds-global-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search all fields…"/><kbd>/</kbd></label>}
                        {tab === "grid" && <button className="ds-utility-button" onClick={() => setQuery("")}><Filter size={14}/> Clear search</button>}
                      </div>
                    </div>

                    {tab === "grid" && (
                      <>
                        <div className="ds-grid-caption"><span><strong>{activeSheet}</strong> <i/> {fmt(rows.length)} records <i/> {columns.length} fields</span><span>EDIT IN SESSION · DOUBLE CLICK OR PRESS ENTER</span></div>
                        <WorkbookGrid key={datasetId + ":" + activeSheet} rows={rows} columns={columns} query={query} onBulkChange={applyCellChanges} lockedCells={currentSheet?.lockedCells || currentSheet?.formulaCells || []} formulaCells={currentSheet?.formulaCells || []} formulaInventory={currentSheet?.formulaInventory || []} numberFormats={currentSheet?.numberFormats || {}} date1904={currentSheet?.date1904 || false} rowNumbers={currentSheet?.rowNumbers || []} columnNumbers={currentSheet?.columnNumbers || []} navigationTarget={pendingNavigation?.sheet === activeSheet ? pendingNavigation : null} onNavigationComplete={(token) => setPendingNavigation((current) => current?.token === token ? null : current)}/>
                        <div className="ds-grid-foot"><span><Check size={14}/> Changes apply to this session only.</span><span>{dataset.edits?.length ? "FORMULA RESULTS MAY BE STALE · RECALCULATE IN EXCEL" : "FORMULA CELLS LOCKED · CACHED RESULTS SHOWN"}</span></div>
                      </>
                    )}

                    {tab === "fields" && (
                      <div className="ds-field-view">
                        <div className="ds-field-intro"><div><span>FIELD CATALOG</span><h2>Understand each column.</h2></div><p>Basic column profiling for the active worksheet. Open Diagnostics for formula integrity checks and dependency tracing.</p></div>
                        {columns.length ? (
                          <div className="ds-field-table-wrap"><table className="ds-field-table">
                            <thead><tr><th>FIELD NAME</th><th>DETECTED TYPE</th><th>NON-EMPTY</th><th>UNIQUE</th><th>MINIMUM</th><th>MAXIMUM</th></tr></thead>
                            <tbody>{columns.map((column) => {
                              const values = rows.map((row) => row[column]).filter((value) => value !== null && value !== undefined && value !== "");
                              const numbers = values.filter((value) => typeof value === "number" && Number.isFinite(value));
                              const type = numbers.length === values.length ? "Numeric" : values.some((value) => typeof value === "string" && !Number.isNaN(Date.parse(value))) ? "Date / text" : "Category / text";
                              return <tr key={column}><td><strong>{column}</strong></td><td><span className="ds-type-chip">{type}</span></td><td>{fmt(values.length)}</td><td>{fmt(new Set(values.map(String)).size)}</td><td>{numbers.length ? fmt(numbers.reduce((a, b) => (b < a ? b : a))) : "—"}</td><td>{numbers.length ? fmt(numbers.reduce((a, b) => (b > a ? b : a))) : "—"}</td></tr>;
                            })}</tbody>
                          </table></div>
                        ) : <p className="ds-no-fields">No tabular fields were detected in this worksheet.</p>}
                      </div>
                    )}

                    {tab === "diagnostics" && (
                      <div className="ds-diagnostics-view">
                        <div className="ds-field-intro"><div><span>WORKBOOK INTEGRITY</span><h2>Inspect the structure.</h2></div><p>The local engine scans workbook metadata and formula cells. It does not calculate formulas or alter the source file.</p></div>
                        <FinanceDataHealthPanel rows={rows} columns={columns} date1904={currentSheet?.date1904 || false}/>
                        <WorkbookAuditPanel file={dataset.sourceFile} sheets={dataset.sheets} activeSheet={activeSheet} onSelectSheet={selectSheet} formulaInventory={currentSheet?.formulaInventory || []} formulaCount={currentSheet?.formulaCount || 0} formulaInventoryComplete={currentSheet?.formulaInventoryComplete ?? true} cachedErrors={currentSheet?.cachedErrors || []} cachedErrorCount={currentSheet?.cachedErrorCount || 0}/>
                        <FormulaAuditPanel file={dataset.sourceFile} onNavigate={navigateToAuditCell}/>
                      </div>
                    )}
                  </div>
                </>
              )}
              {error && <div className="ds-error" role="alert">{error}</div>}
            </section>
          )}
        </main>

        <footer className="ds-footer"><span>DATASENSE / FINANCIAL WORKBENCH</span><span><LockKeyhole size={12}/> LOCAL PROCESSING · AI OPTIONAL</span><span>BUILD 0.2</span></footer>
      </div>
      <input ref={inputRef} type="file" accept=".csv,.xlsx,.xls,.xlsm,.xltx,.xltm" hidden onChange={(event) => importFile(event.target.files?.[0])}/>
      {sidebarOpen && <button className="ds-sidebar-backdrop" onClick={() => setSidebarOpen(false)} aria-label="Close navigation overlay"/>}
    </div>
  );
}

export default App;
