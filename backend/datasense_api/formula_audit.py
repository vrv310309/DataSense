"""Read-only formula analysis and dependency tracing for modern Excel workbooks."""
from __future__ import annotations

import bisect
import hashlib
import io
import re
import zipfile
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from typing import Any

from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.formula.tokenizer import Token
from openpyxl.utils import column_index_from_string, get_column_letter, range_boundaries

SCHEMA_VERSION = "1.0"
MAX_FORMULAS = 200_000
MAX_CELLS_SCANNED = 2_000_000
MAX_FINDINGS_PER_CODE = 200
MAX_GRAPH_EDGES = 250_000
MAX_ARCHIVE_ENTRIES = 10_000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_ARCHIVE_MEMBER_BYTES = 100 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200
VOLATILE_FUNCTIONS = {"OFFSET", "INDIRECT", "TODAY", "NOW", "RAND", "RANDBETWEEN"}
_CELL_RE = re.compile(r"^\$?([A-Za-z]{1,3})\$?(\d+)$")
_CACHE: OrderedDict[str, "FormulaModel"] = OrderedDict()


class FormulaAuditError(ValueError):
    """A workbook cannot be audited safely."""


@dataclass(frozen=True)
class Ref:
    kind: str
    sheet: str | None = None
    bounds: tuple[int, int, int, int] | None = None
    text: str = ""

    def contains(self, sheet: str, row: int, col: int) -> bool:
        if self.kind != "range" or self.sheet != sheet or not self.bounds:
            return False
        min_col, min_row, max_col, max_row = self.bounds
        return min_col <= col <= max_col and min_row <= row <= max_row

    def label(self) -> str:
        if not self.bounds:
            return self.text
        min_col, min_row, max_col, max_row = self.bounds
        first = f"{get_column_letter(min_col)}{min_row}"
        last = f"{get_column_letter(max_col)}{max_row}"
        return f"{self.sheet}!{first if first == last else first + ':' + last}"


@dataclass
class FormulaCell:
    sheet: str
    row: int
    col: int
    formula: str
    refs: list[Ref] = field(default_factory=list)
    functions: set[str] = field(default_factory=set)
    constants: list[str] = field(default_factory=list)
    pattern: str = ""
    cached: Any = None
    has_cached: bool = False
    cached_error: str | None = None

    @property
    def coord(self) -> str:
        return f"{get_column_letter(self.col)}{self.row}"

    @property
    def key(self) -> tuple[str, int, int]:
        return self.sheet, self.row, self.col


@dataclass
class FormulaModel:
    formulas: dict[tuple[str, int, int], FormulaCell] = field(default_factory=dict)
    sheets: list[str] = field(default_factory=list)
    hidden_sheets: set[str] = field(default_factory=set)
    names: dict[str, list[Ref]] = field(default_factory=dict)
    unresolved_names: set[str] = field(default_factory=set)
    constants: dict[tuple[str, int, int], Any] = field(default_factory=dict)
    unparsed: list[dict[str, str]] = field(default_factory=list)
    cells_scanned: int = 0
    complete: bool = True
    external_link_count: int = 0
    cycle_scan_complete: bool = True
    by_sheet: dict[str, list[FormulaCell]] = field(default_factory=lambda: defaultdict(list))
    _index: dict[str, tuple[dict[int, list[tuple[int, FormulaCell]]], dict[int, list[tuple[int, FormulaCell]]]]] | None = field(default=None, repr=False)

    def expand(self, formula: FormulaCell) -> list[Ref]:
        expanded = []
        for ref in formula.refs:
            if ref.kind == "name":
                expanded.extend(self.names.get(ref.text.upper(), [Ref("unsupported", text=ref.text)]))
            else:
                expanded.append(ref)
        return expanded

    def _sheet_index(self, sheet: str):
        """Per-sheet column/row indexes so range lookups cost O(matches),
        not O(all formulas on the sheet). Built once, lazily."""
        if self._index is None:
            self._index = {}
            for name, cells in self.by_sheet.items():
                by_col: dict[int, list[tuple[int, FormulaCell]]] = defaultdict(list)
                by_row: dict[int, list[tuple[int, FormulaCell]]] = defaultdict(list)
                for cell in cells:
                    by_col[cell.col].append((cell.row, cell))
                    by_row[cell.row].append((cell.col, cell))
                for entries in list(by_col.values()) + list(by_row.values()):
                    entries.sort(key=lambda entry: entry[0])
                self._index[name] = (dict(by_col), dict(by_row))
        return self._index.get(sheet, ({}, {}))

    def precedents(self, formula: FormulaCell, limit: int | None = None) -> list[FormulaCell]:
        found: dict[tuple[str, int, int], FormulaCell] = {}
        for ref in self.expand(formula):
            if ref.kind != "range" or not ref.bounds or not ref.sheet:
                continue
            min_col, min_row, max_col, max_row = ref.bounds
            by_col, by_row = self._sheet_index(ref.sheet)
            # Walk the narrower dimension; bisect bounds the other.
            if max_col - min_col <= max_row - min_row:
                lanes = ((by_col.get(col, []), min_row, max_row) for col in range(min_col, max_col + 1))
            else:
                lanes = ((by_row.get(row, []), min_col, max_col) for row in range(min_row, max_row + 1))
            for entries, low, high in lanes:
                start = bisect.bisect_left(entries, low, key=lambda entry: entry[0])
                for pos, item in entries[start:]:
                    if pos > high:
                        break
                    found[item.key] = item
                    if limit is not None and len(found) > limit:
                        return list(found.values())
        return list(found.values())

    def dependents(self, sheet: str, row: int, col: int) -> list[FormulaCell]:
        return [item for item in self.formulas.values()
                if any(ref.contains(sheet, row, col) for ref in self.expand(item))]

    def cycles(self) -> list[list[tuple[str, int, int]]]:
        graph = {}
        edges = 0
        for key, formula in self.formulas.items():
            neighbours = [item.key for item in self.precedents(formula, limit=MAX_GRAPH_EDGES - edges)]
            edges += len(neighbours)
            if edges > MAX_GRAPH_EDGES:
                self.cycle_scan_complete = False
                return []
            graph[key] = neighbours

        # Iterative Tarjan: avoids Python recursion limits on long formula chains.
        index, low, stack, on_stack, cycles = {}, {}, [], set(), []
        counter = 0
        for root in graph:
            if root in index:
                continue
            index[root] = low[root] = counter
            counter += 1
            stack.append(root)
            on_stack.add(root)
            work = [(root, iter(graph[root]))]
            while work:
                node, children = work[-1]
                try:
                    child = next(children)
                except StopIteration:
                    work.pop()
                    if work:
                        parent = work[-1][0]
                        low[parent] = min(low[parent], low[node])
                    if low[node] == index[node]:
                        component = []
                        while True:
                            member = stack.pop()
                            on_stack.discard(member)
                            component.append(member)
                            if member == node:
                                break
                        if len(component) > 1 or node in graph[node]:
                            cycles.append(sorted(component))
                    continue
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(graph.get(child, []))))
                elif child in on_stack:
                    low[node] = min(low[node], index[child])
        return cycles


def _split_sheet(value: str) -> tuple[str | None, str]:
    if "!" not in value:
        return None, value
    sheet, address = value.rsplit("!", 1)
    if sheet.startswith("'") and sheet.endswith("'"):
        sheet = sheet[1:-1].replace("''", "'")
    return sheet, address


def _parse_ref(value: str, current_sheet: str, sheets: set[str], names: set[str]) -> Ref:
    raw = value.strip()
    upper = raw.upper()
    if "#REF!" in upper:
        return Ref("ref_error", text=raw)
    if "[" in raw and "]" in raw:
        return Ref("external" if raw.lstrip("'").startswith("[") or re.search(r"\[\d+\]", raw) or "!" in raw else "structured", text=raw)
    sheet, address = _split_sheet(raw)
    if sheet and ":" in sheet:
        return Ref("unsupported", sheet=sheet, text=raw)
    if sheet and sheet not in sheets:
        actual_sheet = next((name for name in sheets if name.casefold() == sheet.casefold()), None)
        if actual_sheet is None:
            return Ref("ref_error", sheet=sheet, text=raw)
        sheet = actual_sheet
    target = sheet or current_sheet
    if re.fullmatch(r"\$?[A-Za-z]{1,3}\$?[1-9][0-9]*(?::\$?[A-Za-z]{1,3}\$?[1-9][0-9]*)?", address):
        try:
            bounds = range_boundaries(address.replace("$", ""))
            if bounds[0] and bounds[1] and bounds[2] and bounds[3]:
                return Ref("range", target, bounds, raw)
        except ValueError:
            pass
    if re.fullmatch(r"\$?[A-Za-z_\\][A-Za-z0-9_.]*", address.replace("$", "")):
        name = address.replace("$", "")
        if name.upper() not in {"TRUE", "FALSE"}:
            return Ref("name", text=name)
    return Ref("unsupported", text=raw)


def _relative_pattern(formula: str, sheet: str, row: int, col: int,
                      sheets: set[str], names: set[str]) -> tuple[str, list[Ref], set[str], list[str]]:
    refs, functions, constants, parts = [], set(), [], []
    for token in Tokenizer(formula).items:
        if token.type == Token.OPERAND and token.subtype == Token.RANGE:
            ref = _parse_ref(token.value, sheet, sheets, names)
            refs.append(ref)
            if ref.kind == "range":
                sh, addr = _split_sheet(token.value)
                prefix = (sh + "!") if sh else ""
                def relative(address: str) -> str:
                    match = _CELL_RE.match(address)
                    if not match:
                        return address
                    c, r = column_index_from_string(match.group(1).upper()), int(match.group(2))
                    col_abs = "$" in address.split(match.group(1))[0]
                    row_abs = "$" in address[address.find(match.group(1)) + len(match.group(1)):]
                    return ("C" + str(c) if col_abs else "C[" + str(c-col) + "]") + ("R" + str(r) if row_abs else "R[" + str(r-row) + "]")
                parts.append(prefix + ":".join(relative(x) for x in addr.split(":")))
            else:
                parts.append(token.value)
        elif token.type == Token.OPERAND and token.subtype == Token.ERROR:
            if token.value.upper().startswith("#REF"):
                refs.append(Ref("ref_error", text=token.value))
            parts.append(token.value)
        else:
            if token.type == Token.FUNC and token.subtype == Token.OPEN:
                functions.add(token.value.rstrip("(").upper())
            if token.type == Token.OPERAND and token.subtype == Token.NUMBER:
                constants.append(token.value)
            if token.type != Token.WSPACE:
                parts.append(token.value)
    return "".join(parts), refs, functions, constants


def _validate_archive(content: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_ENTRIES:
                raise FormulaAuditError("Workbook archive contains too many files to inspect safely.")
            total = 0
            for item in members:
                if item.is_dir():
                    continue
                total += item.file_size
                if item.file_size > MAX_ARCHIVE_MEMBER_BYTES:
                    raise FormulaAuditError("A workbook component is too large to inspect safely.")
                if item.file_size > 1_000_000 and item.file_size / max(item.compress_size, 1) > MAX_COMPRESSION_RATIO:
                    raise FormulaAuditError("Workbook archive has an unsafe compression ratio.")
                if total > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise FormulaAuditError("Workbook expands beyond the local audit size limit.")
    except FormulaAuditError:
        raise
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise FormulaAuditError("This file is not a valid modern Excel workbook or is damaged.") from exc


def build_model(filename: str, content: bytes) -> FormulaModel:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix not in {"xlsx", "xlsm", "xltx", "xltm"}:
        raise FormulaAuditError("Formula audit supports XLSX, XLSM, XLTX and XLTM workbooks.")
    if not content or not zipfile.is_zipfile(io.BytesIO(content)):
        raise FormulaAuditError("This file is not a valid modern Excel workbook or is damaged.")
    _validate_archive(content)
    workbook = cached = None
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=False, keep_links=True, read_only=False)
        cached = load_workbook(io.BytesIO(content), data_only=True, keep_links=True, read_only=False)
    except Exception as exc:
        if workbook:
            workbook.close()
        if cached:
            cached.close()
        raise FormulaAuditError("Excel could not open this workbook. It may be damaged or unsupported.") from exc

    model = FormulaModel()
    try:
        model.sheets = list(workbook.sheetnames)
        model.hidden_sheets = {ws.title for ws in workbook.worksheets if ws.sheet_state != "visible"}
        model.external_link_count = len(getattr(workbook, "_external_links", []) or [])
        sheet_set = set(model.sheets)
        dimensions = {ws.title: (ws.max_row or 1, ws.max_column or 1) for ws in workbook.worksheets}
        defined_names = {name.upper() for name in workbook.defined_names}
        for name, defined in workbook.defined_names.items():
            refs = []
            try:
                for destination_sheet, destination_range in defined.destinations:
                    quoted = "'" + destination_sheet.replace("'", "''") + "'"
                    refs.append(_parse_ref(quoted + "!" + destination_range, "", sheet_set, set()))
            except (AttributeError, TypeError, ValueError):
                raw = getattr(defined, "attr_text", "") or ""
                if raw:
                    refs.append(_parse_ref(raw, "", sheet_set, set()))
            model.names[name.upper()] = refs
            if not refs or any(ref.kind != "range" for ref in refs):
                model.unresolved_names.add(name.upper())

        stop = False
        for ws in workbook.worksheets:
            cached_ws = cached[ws.title]
            for row_cells in ws.iter_rows():
                for cell in row_cells:
                    if model.cells_scanned >= MAX_CELLS_SCANNED:
                        model.complete = False
                        stop = True
                        break
                    model.cells_scanned += 1
                    if cell.value is None:
                        continue
                    if cell.data_type == "f":
                        if len(model.formulas) >= MAX_FORMULAS:
                            model.complete = False
                            continue
                        formula = str(cell.value)
                        try:
                            pattern, refs, functions, constants = _relative_pattern(
                                formula, ws.title, cell.row, cell.column, sheet_set, defined_names
                            )
                        except Exception as exc:
                            model.unparsed.append({"sheet": ws.title, "cell": cell.coordinate, "reason": f"Formula could not be parsed: {exc}"})
                            continue
                        saved = cached_ws[cell.coordinate]
                        item = FormulaCell(ws.title, cell.row, cell.column, formula, refs, functions,
                                            constants, pattern, saved.value, saved.value is not None,
                                            str(saved.value) if saved.data_type == "e" else None)
                        model.formulas[item.key] = item
                        model.by_sheet[ws.title].append(item)
                    elif cell.data_type in {"n", "d"}:
                        model.constants[(ws.title, cell.row, cell.column)] = cell.value
                if stop:
                    break
            if stop:
                break
    finally:
        workbook.close()
        cached.close()
    return model


def get_model(filename: str, content: bytes) -> FormulaModel:
    key = hashlib.sha256(content).hexdigest() + filename.lower().rsplit(".", 1)[-1]
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    model = build_model(filename, content)
    _CACHE[key] = model
    while len(_CACHE) > 1:
        _CACHE.popitem(last=False)
    return model


def _finding(code: str, severity: str, formula: FormulaCell | None, message: str, **details: Any) -> dict[str, Any]:
    return {"code": code, "severity": severity, "sheet": formula.sheet if formula else None,
            "cell": formula.coord if formula else None, "message": message, "details": details}


def _consistency(model: FormulaModel) -> list[dict[str, Any]]:
    findings = []
    for axis in ("row", "column"):
        groups = defaultdict(dict)
        for formula in model.formulas.values():
            line, position = (formula.row, formula.col) if axis == "row" else (formula.col, formula.row)
            groups[(formula.sheet, line)][position] = formula
        for (sheet, line), positions in groups.items():
            ordered = sorted(positions)
            for i in range(1, len(ordered) - 1):
                left, middle, right = (positions[ordered[i - 1]], positions[ordered[i]], positions[ordered[i + 1]])
                if left.pattern == right.pattern and middle.pattern != left.pattern:
                    findings.append(_finding("inconsistent_formula", "warning", middle,
                        f"Formula differs from its {axis} neighbours, which share one pattern.",
                        neighbour=left.coord, neighbour_formula=left.formula, candidate_formula=middle.formula, axis=axis))
            for left_pos, right_pos in zip(ordered, ordered[1:]):
                if right_pos - left_pos != 2:
                    continue
                left, right = positions[left_pos], positions[right_pos]
                if left.pattern != right.pattern:
                    continue
                row, col = (line, left_pos + 1) if axis == "row" else (left_pos + 1, line)
                key = (sheet, row, col)
                if key in model.constants:
                    findings.append({"code":"hardcoded_value_in_formula_range","severity":"warning",
                        "sheet":sheet,"cell":f"{get_column_letter(col)}{row}",
                        "message":"A typed number sits between two cells that share the same formula pattern.",
                        "details":{"value":model.constants[key],"neighbour_formula":left.formula,"axis":axis}})
    unique, seen = [], set()
    for item in findings:
        key = (item["code"], item["sheet"], item["cell"])
        if key not in seen:
            seen.add(key); unique.append(item)
    return unique


def audit(model: FormulaModel) -> dict[str, Any]:
    findings = []
    constant_groups = defaultdict(list)
    for formula in model.formulas.values():
        for ref in formula.refs:
            if ref.kind == "ref_error":
                findings.append(_finding("broken_reference","error",formula,
                    f"Formula refers to a deleted or missing location ({ref.text}).",reference=ref.text))
            elif ref.kind == "external":
                findings.append(_finding("external_reference","warning",formula,
                    "Formula depends on an external workbook that DataSense does not open.",reference=ref.text))
            elif ref.kind == "structured":
                findings.append(_finding("unsupported_structured_reference","info",formula,
                    "Table/structured reference is not traced in this version.",reference=ref.text))
            elif ref.kind == "unsupported":
                findings.append(_finding("unsupported_reference","info",formula,
                    f"Reference '{ref.text}' could not be interpreted.",reference=ref.text))
            elif ref.kind == "name":
                if ref.text.upper() not in model.names:
                    findings.append(_finding("unresolved_name","warning",formula,
                        f"Name '{ref.text}' is not defined in this workbook.",name=ref.text))
                elif ref.text.upper() in model.unresolved_names:
                    findings.append(_finding("unsupported_name_definition","info",formula,
                        f"Name '{ref.text}' does not resolve to plain cell ranges.",name=ref.text))
        if formula.cached_error:
            findings.append(_finding("cached_error","error",formula,
                f"Cached result is an Excel error ({formula.cached_error}).",error=formula.cached_error))
        elif not formula.has_cached:
            findings.append(_finding("missing_cached_value","info",formula,
                "No cached result is stored for this formula; it has not been calculated in the saved file."))
        volatile = sorted(formula.functions & VOLATILE_FUNCTIONS)
        if volatile:
            findings.append(_finding("volatile_function","info",formula,
                "Uses volatile function(s): " + ", ".join(volatile) + ".",functions=volatile))
        embedded = [value for value in formula.constants if value not in {"0","1","-1"}]
        if embedded:
            constant_groups[(formula.sheet,formula.pattern)].append((formula,embedded))
    for group in constant_groups.values():
        first, embedded = sorted(group,key=lambda pair:(pair[0].row,pair[0].col))[0]
        findings.append(_finding("hardcoded_constant_in_formula","info",first,
            f"Formula embeds typed number(s): {', '.join(embedded)}. Same pattern in {len(group)} cell(s).",
            constants=embedded,cells_with_pattern=len(group)))
    findings.extend(_consistency(model))
    cycles = model.cycles()
    for component in cycles:
        first = model.formulas[component[0]]
        labels = [f"{s}!{get_column_letter(c)}{r}" for s,r,c in component[:50]]
        findings.append(_finding("circular_reference","error",first,
            f"Circular reference involving {len(component)} cell(s).",cells=labels))
    for item in model.unparsed:
        findings.append({"code":"formula_not_analysed","severity":"info","sheet":item["sheet"],
            "cell":item["cell"],"message":item["reason"],"details":{}})
    if model.external_link_count:
        findings.append(_finding("external_links_present","warning",None,
            f"Workbook contains {model.external_link_count} external link(s); targets were not accessed."))
    for sheet in sorted({f.sheet for f in model.formulas.values()} & model.hidden_sheets):
        findings.append({"code":"hidden_sheet_formulas","severity":"info","sheet":sheet,"cell":None,
            "message":"Hidden sheet contains formulas.","details":{}})

    findings.sort(key=lambda item: ({"error":0,"warning":1,"info":2}[item["severity"]],item["code"],item["sheet"] or "",item["cell"] or ""))
    counts = defaultdict(int)
    per_code = defaultdict(int)
    kept, dropped = [], defaultdict(int)
    for item in findings:
        counts[item["severity"]] += 1
        code = item["code"]
        if per_code[code] < MAX_FINDINGS_PER_CODE:
            item["id"] = f"F{len(kept)+1:04d}"
            kept.append(item)
        else:
            dropped[code] += 1
        per_code[code] += 1
    limitations = [
        "Structured table references, 3-D sheet ranges and dynamic-array spills are not traced.",
        "Only workbook-scoped names that resolve to plain cell ranges are traced.",
        "Consistency checks flag adjacent formula-pattern differences as candidates, not proven errors.",
        "INDIRECT and OFFSET targets cannot be resolved without calculation.",
    ]
    if not model.cycle_scan_complete:
        limitations.append("Circular-reference analysis stopped at its dependency-edge safety limit; no cycle findings are reported.")
    return {
        "schema_version":SCHEMA_VERSION,
        "calculation_state":{"recalculated":False,"label":"Formula text and cached values only. DataSense has not recalculated this workbook."},
        "summary":{"formula_count":len(model.formulas),"sheet_count":len(model.sheets),
            "error":counts["error"],"warning":counts["warning"],"info":counts["info"],
            "circular_groups":len(cycles),"cells_scanned":model.cells_scanned,
            "complete":model.complete,"cycle_scan_complete":model.cycle_scan_complete},
        "findings":kept,"truncated":dict(dropped),"limitations":limitations,
    }


def audit_workbook(filename: str, content: bytes) -> dict[str, Any]:
    return audit(get_model(filename, content))


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def trace_cell(filename: str, content: bytes, sheet: str, cell: str, depth: int = 2, limit: int = 200) -> dict[str, Any]:
    model = get_model(filename, content)
    if sheet not in model.sheets:
        raise FormulaAuditError(f"Sheet '{sheet}' was not found.")
    match = _CELL_RE.match(cell.strip())
    if not match:
        raise FormulaAuditError("Cell must be a single address such as B7.")
    try:
        col, row = column_index_from_string(match.group(1).upper()), int(match.group(2))
    except ValueError as exc:
        raise FormulaAuditError("Cell address is outside Excel's supported range.") from exc
    if not (1 <= row <= 1_048_576 and 1 <= col <= 16_384):
        raise FormulaAuditError("Cell address is outside Excel's supported range.")
    depth = max(1,min(int(depth),6))
    target = model.formulas.get((sheet,row,col))

    def precedents(formula: FormulaCell, level: int, seen: set) -> list[dict[str, Any]]:
        output = []
        formula_cells = model.precedents(formula)
        for ref in model.expand(formula):
            if ref.kind != "range":
                output.append({"kind":ref.kind,"reference":ref.text,"children":[]})
                continue
            children = [item for item in formula_cells if ref.contains(item.sheet,item.row,item.col)]
            node = {"kind":"range","reference":ref.label(),"sheet":ref.sheet,"formula_cells":len(children),"children":[]}
            if level < depth:
                for child in children[:20]:
                    if child.key not in seen:
                        node["children"].append({"kind":"formula","reference":f"{child.sheet}!{child.coord}",
                            "formula":child.formula,"children":precedents(child,level+1,seen|{child.key})})
            output.append(node)
            if len(output) >= limit:
                break
        return output

    dependents = model.dependents(sheet,row,col)
    return {
        "schema_version":SCHEMA_VERSION,"sheet":sheet,"cell":f"{get_column_letter(col)}{row}",
        "is_formula":target is not None,"formula":target.formula if target else None,
        "cached_value":_json_safe(target.cached if target else model.constants.get((sheet,row,col))),
        "calculation_state":"cached" if target and target.has_cached else ("not_calculated" if target else "constant"),
        "precedents":precedents(target,1,{target.key}) if target else [],
        "dependents":[{"reference":f"{item.sheet}!{item.coord}","formula":item.formula} for item in dependents[:limit]],
        "dependent_count":len(dependents),
        "limitations":["Precedents show ranges as written; only formula cells inside them are expanded."],
    }
