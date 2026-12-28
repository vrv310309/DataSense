// Pure workbook helpers shared by the UI and unit tests. Extracted from
// App.jsx / WorkbookGrid.jsx so the data-integrity-critical logic (header
// de-duplication, CSV formula-injection escaping, typed-value coercion)
// is regression-tested in CI.
import * as XLSX from "xlsx";

export function uniqueHeaders(headerRow, columnCount) {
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
export function escapeCsvCell(value) {
  return typeof value === "string" && /^[\t\r ]*[=+\-@]/.test(value) ? "'" + value : value;
}


export function coerceValue(raw, current, format, date1904) {
  const text = String(raw);
  if (text === "") return null;
  const cleanFormat = String(format || "").split(";")[0]
    .replace(/"[^"]*"/g, "")
    .replace(/\\./g, "")
    .replace(/\[[^\]]*\]/g, "");
  const looksLikeDate = Boolean(format && XLSX.SSF.is_date(format));
  if (looksLikeDate && /^\d{4}-\d{2}-\d{2}$/.test(text.trim())) {
    const date = new Date(text.trim() + "T00:00:00Z");
    if (!Number.isNaN(date.getTime())) {
      return (date.getTime() - (date1904 ? Date.UTC(1904, 0, 1) : Date.UTC(1899, 11, 30))) / 86400000;
    }
  }
  const hasNumericMask = /[0#?]/.test(cleanFormat) && !looksLikeDate;
  const numericText = text.trim().replace(/,/g, "");
  const percentText = hasNumericMask && String(format).includes("%") && numericText.endsWith("%")
    ? numericText.slice(0, -1) : numericText;
  const numericLiteral = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(percentText);
  const preserveLeadingZeroId = /^0\d+$/.test(numericText);
  if ((typeof current === "number" || (current == null && numericLiteral && (hasNumericMask || !preserveLeadingZeroId))) && numericText !== "") {
    const percentInput = hasNumericMask && String(format).includes("%") && numericText.endsWith("%");
    const numeric = Number(percentInput ? numericText.slice(0, -1) : numericText);
    if (Number.isFinite(numeric)) return percentInput ? numeric / 100 : numeric;
  }
  if (typeof current === "boolean") {
    const value = text.trim().toLowerCase();
    if (["true", "1", "yes"].includes(value)) return true;
    if (["false", "0", "no"].includes(value)) return false;
  }
  return raw;
}

