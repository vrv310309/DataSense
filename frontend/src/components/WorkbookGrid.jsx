import { useEffect, useMemo, useRef, useState } from "react";
import * as XLSX from "xlsx";
import { ArrowDown, ArrowUp, Clipboard, Filter, Pencil, Search } from "lucide-react";
import "../workbook-grid.css";

const ROW_HEIGHT = 38;
const OVERSCAN = 8;

function formatCell(value, rowIndex, columnIndex, numberFormats) {
  if (value == null || value === "") return "—";
  const format = numberFormats[rowIndex + ":" + columnIndex];
  if (typeof value === "number" && format) {
    try { return XLSX.SSF.format(format, value); } catch { /* fall through to a safe number format */ }
  }
  if (typeof value === "number") return new Intl.NumberFormat("en-IN", { maximumFractionDigits: 8 }).format(value);
  return String(value);
}

function coerceValue(raw, current, format, date1904) {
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
  const numericLiteral = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(numericText);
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

export default function WorkbookGrid({ rows = [], columns = [], query = "", onBulkChange, lockedCells = [], formulaCells = [], formulaInventory = [], numberFormats = {}, date1904 = false, rowNumbers = [], columnNumbers = [], navigationTarget = null, onNavigationComplete }) {
  const viewportRef = useRef(null);
  const [scrollTop, setScrollTop] = useState(0);
  const [filters, setFilters] = useState({});
  const [sort, setSort] = useState(null);
  const [selected, setSelected] = useState({ viewRow: 0, column: 0 });
  const [editing, setEditing] = useState(null);
  const locked = useMemo(() => new Set(lockedCells), [lockedCells]);
  const formulas = useMemo(() => new Set(formulaCells), [formulaCells]);
  const formulaByCell = useMemo(() => new Map(formulaInventory.map((item) => [item.cell, item])), [formulaInventory]);

  useEffect(() => {
    if (viewportRef.current) viewportRef.current.scrollTop = 0;
    setScrollTop(0);
    setSelected({ viewRow: 0, column: 0 });
  }, [query, filters, sort]);

  const visibleRows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const entries = rows.map((row, sourceIndex) => ({ row, sourceIndex }));
    const filtered = entries.filter(({ row }) => {
      const globalMatch = !needle || columns.some((column) => String(row[column] ?? "").toLowerCase().includes(needle));
      const columnMatch = columns.every((column) => {
        const value = filters[column]?.trim().toLowerCase();
        return !value || String(row[column] ?? "").toLowerCase().includes(value);
      });
      return globalMatch && columnMatch;
    });
    if (sort) {
      filtered.sort((left, right) => {
        const a = left.row[sort.column];
        const b = right.row[sort.column];
        let comparison = 0;
        if (a == null && b != null) comparison = 1;
        else if (b == null && a != null) comparison = -1;
        else if (typeof a === "number" && typeof b === "number") comparison = a - b;
        else comparison = String(a ?? "").localeCompare(String(b ?? ""), undefined, { numeric: true, sensitivity: "base" });
        if (sort.direction === "desc") comparison *= -1;
        return comparison || left.sourceIndex - right.sourceIndex;
      });
    }
    return filtered;
  }, [rows, columns, query, filters, sort]);

  const start = Math.max(0, Math.floor(scrollTop / ROW_HEIGHT) - OVERSCAN);
  const viewportHeight = viewportRef.current?.clientHeight || 480;
  const end = Math.min(visibleRows.length, Math.ceil((scrollTop + viewportHeight) / ROW_HEIGHT) + OVERSCAN);
  const windowRows = visibleRows.slice(start, end);
  const topSpace = start * ROW_HEIGHT;
  const bottomSpace = Math.max(0, (visibleRows.length - end) * ROW_HEIGHT);
  const selectedEntry = visibleRows[selected.viewRow];
  const selectedColumn = columns[selected.column];
  const selectedSourceRow = selectedEntry ? rowNumbers[selectedEntry.sourceIndex] : null;
  const selectedSourceColumn = selectedColumn ? columnNumbers[selected.column] : null;
  const selectedCell = selectedSourceRow && selectedSourceColumn
    ? XLSX.utils.encode_cell({ r: selectedSourceRow - 1, c: selectedSourceColumn - 1 })
    : null;
  const selectedFormula = selectedCell ? formulaByCell.get(selectedCell) : null;

  function focusCell(viewRow, column) {
    const next = {
      viewRow: Math.max(0, Math.min(visibleRows.length - 1, viewRow)),
      column: Math.max(0, Math.min(columns.length - 1, column)),
    };
    setSelected(next);
    const viewport = viewportRef.current;
    if (viewport) {
      const rowTop = next.viewRow * ROW_HEIGHT;
      const rowBottom = rowTop + ROW_HEIGHT;
      if (rowTop < viewport.scrollTop) viewport.scrollTop = rowTop;
      else if (rowBottom > viewport.scrollTop + viewport.clientHeight) {
        viewport.scrollTop = Math.max(0, rowBottom - viewport.clientHeight);
      }
      setScrollTop(viewport.scrollTop);
    }
    requestAnimationFrame(() => requestAnimationFrame(() => {
      viewportRef.current?.querySelector('[data-cell-position="' + next.viewRow + "-" + next.column + '"]')?.focus();
    }));
  }

  useEffect(() => {
    if (!navigationTarget) return;
    setFilters({});
    setSort(null);
    setEditing(null);
  }, [navigationTarget?.token]);

  useEffect(() => {
    if (!navigationTarget || sort || Object.values(filters).some((value) => String(value || "").trim())) return;
    const match = /^\$?([A-Za-z]{1,3})\$?([1-9][0-9]*)$/.exec(navigationTarget.cell || "");
    if (!match) return;
    let columnNumber;
    try { columnNumber = XLSX.utils.decode_col(match[1].toUpperCase()) + 1; } catch { return; }
    const sourceRowNumber = Number(match[2]);
    const sourceRow = rowNumbers.indexOf(sourceRowNumber);
    const column = columnNumbers.indexOf(columnNumber);
    if (sourceRow < 0 || column < 0) return;
    const viewRow = visibleRows.findIndex((entry) => entry.sourceIndex === sourceRow);
    if (viewRow < 0) return;
    focusCell(viewRow, column);
    onNavigationComplete?.(navigationTarget.token);
  }, [navigationTarget, filters, sort, visibleRows, rowNumbers, columnNumbers, onNavigationComplete]);

  function commitCell(viewRow, column, rawValue) {
    const entry = visibleRows[viewRow];
    const columnName = columns[column];
    if (!entry || !columnName || locked.has(entry.sourceIndex + ":" + column)) return;
    onBulkChange?.([{
      rowIndex: entry.sourceIndex,
      column: columnName,
      value: coerceValue(rawValue, entry.row[columnName], numberFormats[entry.sourceIndex + ":" + column], date1904),
    }]);
    setEditing(null);
  }

  function isEditableTarget(target) {
    return ["INPUT", "TEXTAREA", "SELECT"].includes(target?.tagName) || target?.isContentEditable;
  }

  function handleCopy(event) {
    if (isEditableTarget(event.target)) return;
    const entry = visibleRows[selected.viewRow];
    const column = columns[selected.column];
    if (!entry || !column) return;
    event.clipboardData.setData("text/plain", String(entry.row[column] ?? ""));
    event.preventDefault();
  }

  function handlePaste(event) {
    if (isEditableTarget(event.target)) return;
    const pasted = event.clipboardData.getData("text/plain");
    if (!pasted || !visibleRows.length) return;
    const matrix = pasted.replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/\n$/, "").split("\n").map((line) => line.split("\t"));
    const changes = [];
    matrix.forEach((line, rowOffset) => {
      const entry = visibleRows[selected.viewRow + rowOffset];
      if (!entry) return;
      line.forEach((value, columnOffset) => {
        const columnName = columns[selected.column + columnOffset];
        if (!columnName || locked.has(entry.sourceIndex + ":" + (selected.column + columnOffset))) return;
        changes.push({
          rowIndex: entry.sourceIndex,
          column: columnName,
          value: coerceValue(value, entry.row[columnName], numberFormats[entry.sourceIndex + ":" + (selected.column + columnOffset)], date1904),
        });
      });
    });
    if (changes.length) {
      event.preventDefault();
      onBulkChange?.(changes);
    }
  }

  function handleCellKeyDown(event, viewRow, column) {
    if (event.key === "Enter" || event.key === "F2") {
      event.preventDefault();
      const entry = visibleRows[viewRow];
      if (entry && !locked.has(entry.sourceIndex + ":" + column)) setEditing({ viewRow, column, value: String(entry.row[columns[column]] ?? "") });
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp" || event.key === "ArrowLeft" || event.key === "ArrowRight" || event.key === "Tab") {
      event.preventDefault();
      const rowDelta = event.key === "ArrowDown" ? 1 : event.key === "ArrowUp" ? -1 : 0;
      const colDelta = event.key === "ArrowRight" || event.key === "Tab" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
      let nextRow = viewRow + rowDelta;
      let nextColumn = column + colDelta;
      if (nextColumn >= columns.length) { nextColumn = 0; nextRow += 1; }
      if (nextColumn < 0) { nextColumn = columns.length - 1; nextRow -= 1; }
      focusCell(nextRow, nextColumn);
    }
  }

  return (
    <div className="workbook-grid-shell">
      <div className="workbook-grid-toolbar">
        <span><Clipboard size={13}/> COPY SELECTED CELL / PASTE TABULAR RANGES</span>
        <span><Pencil size={13}/> DOUBLE-CLICK OR PRESS ENTER TO EDIT</span>
        <span className="workbook-grid-count">{visibleRows.length.toLocaleString("en-IN")} ROWS</span>
      </div>
      <div className="workbook-formula-bar" aria-live="polite">
        <span className="workbook-name-box">{selectedCell || "—"}</span>
        <span className="workbook-formula-divider" aria-hidden="true"/>
        <span className="workbook-formula-value" title={selectedFormula?.formula || undefined}>
          {selectedFormula?.formula || (selectedEntry && selectedColumn ? formatCell(selectedEntry.row[selectedColumn], selectedEntry.sourceIndex, selected.column, numberFormats) : "Select a cell")}
        </span>
        {selectedFormula && <span className="workbook-formula-state">FORMULA / SAVED RESULT: {selectedFormula.hasCachedValue ? formatCell(selectedFormula.cachedValue, selectedEntry.sourceIndex, selected.column, numberFormats) : "NOT CALCULATED"}</span>}
      </div>
      <div
        className="workbook-grid-viewport"
        ref={viewportRef}
        onScroll={(event) => setScrollTop(event.currentTarget.scrollTop)}
        onCopy={handleCopy}
        onPaste={handlePaste}
      >
        <table className="workbook-grid">
          <colgroup>
            <col className="workbook-row-number-col"/>
            {columns.map((column) => <col key={column} style={{ width: 180 }}/>)}
          </colgroup>
          <thead>
            <tr>
              <th className="grid-row-number-head">#</th>
              {columns.map((column) => {
                const active = sort?.column === column;
                return (
                  <th key={column}>
                    <button className="grid-sort-button" onClick={() => setSort(current => current?.column === column ? { column, direction: current.direction === "asc" ? "desc" : "asc" } : { column, direction: "asc" })}>
                      <span>{column}</span>
                      {active ? (sort.direction === "asc" ? <ArrowUp size={12}/> : <ArrowDown size={12}/>) : <span className="sort-placeholder"/>}
                    </button>
                  </th>
                );
              })}
            </tr>
            <tr className="grid-filter-row">
              <th className="grid-row-number-head"><Filter size={11}/></th>
              {columns.map((column) => (
                <th key={column}>
                  <label className="grid-column-filter">
                    <Search size={10}/>
                    <input
                      aria-label={"Filter " + column}
                      value={filters[column] || ""}
                      onChange={(event) => setFilters(current => ({ ...current, [column]: event.target.value }))}
                      placeholder="Filter"
                    />
                  </label>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {topSpace > 0 && <tr className="grid-spacer-row" aria-hidden="true"><td colSpan={columns.length + 1} style={{ height: topSpace }}/></tr>}
            {windowRows.map(({ row, sourceIndex }, offset) => {
              const viewIndex = start + offset;
              return (
                <tr key={sourceIndex}>
                  <td className="grid-row-number">{(sourceIndex + 1).toLocaleString("en-IN")}</td>
                  {columns.map((column, columnIndex) => {
                    const isSelected = selected.viewRow === viewIndex && selected.column === columnIndex;
                    const isEditing = editing?.viewRow === viewIndex && editing?.column === columnIndex;
                    return (
                      <td
                        key={column}
                        className={(isSelected ? "grid-cell selected" : "grid-cell") + (locked.has(sourceIndex + ":" + columnIndex) ? " formula-cell" : "")}
                        title={formulas.has(sourceIndex + ":" + columnIndex) ? "Formula cell — protected from direct edits" : locked.has(sourceIndex + ":" + columnIndex) ? "Merged cell interior — protected from direct edits" : undefined}
                        data-cell-position={viewIndex + "-" + columnIndex}
                        tabIndex={isSelected ? 0 : -1}
                        onFocus={() => setSelected({ viewRow: viewIndex, column: columnIndex })}
                        onClick={() => setSelected({ viewRow: viewIndex, column: columnIndex })}
                        onDoubleClick={() => { if (!locked.has(sourceIndex + ":" + columnIndex)) setEditing({ viewRow: viewIndex, column: columnIndex, value: String(row[column] ?? "") }); }}
                        onKeyDown={(event) => handleCellKeyDown(event, viewIndex, columnIndex)}
                      >
                        {isEditing ? (
                          <input
                            autoFocus
                            className="grid-cell-editor"
                            value={editing.value}
                            onChange={(event) => setEditing(current => ({ ...current, value: event.target.value }))}
                            onBlur={(event) => { if (event.currentTarget.dataset.cancel === "true") return; commitCell(viewIndex, columnIndex, editing.value); }}
                            onKeyDown={(event) => {
                              event.stopPropagation();
                              if (event.key === "Enter") event.currentTarget.blur();
                              if (event.key === "Escape") { event.currentTarget.dataset.cancel = "true"; setEditing(null); }
                            }}
                          />
                        ) : (
                          <>
                            <span className={row[column] == null || row[column] === "" ? "grid-null" : ""}>
                              {formatCell(row[column], sourceIndex, columnIndex, numberFormats)}
                            </span>
                            {formulas.has(sourceIndex + ":" + columnIndex) && <small className="grid-formula-tag">fx</small>}
                            {locked.has(sourceIndex + ":" + columnIndex) && !formulas.has(sourceIndex + ":" + columnIndex) && <small className="grid-formula-tag">LOCK</small>}
                          </>
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
            {bottomSpace > 0 && <tr className="grid-spacer-row" aria-hidden="true"><td colSpan={columns.length + 1} style={{ height: bottomSpace }}/></tr>}
          </tbody>
        </table>
        {visibleRows.length === 0 && <div className="grid-empty">No rows match the current filters.</div>}
      </div>
      <div className="workbook-grid-footer">
        <span>ROW VIRTUALIZATION ENABLED</span>
        <span>FIRST COLUMN + HEADERS PINNED</span>
        <span>UNSAVED CHANGES ARE HELD IN THIS SESSION</span>
      </div>
    </div>
  );
}
