"""Conservative cell editing for modern Excel packages.

Only targeted worksheet XML parts are rewritten. Unmodified package entries
(styles, relationships, drawings, charts, VBA, names and external links) are
copied byte-for-byte. Formula cells are deliberately read-only.
"""
from __future__ import annotations

from io import BytesIO
from math import isfinite
from pathlib import PurePath
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any

from openpyxl.utils.cell import coordinate_to_tuple, column_index_from_string, range_boundaries

SUPPORTED_EXTENSIONS = {".xlsx", ".xlsm", ".xltx", ".xltm"}
MAX_CHANGES = 50_000
MAX_UNCOMPRESSED_BYTES = 250 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 20_000

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
DOC_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
XML_NS = "http://www.w3.org/XML/1998/namespace"
WORKBOOK_PART = "xl/workbook.xml"
WORKBOOK_RELS_PART = "xl/_rels/workbook.xml.rels"

ET.register_namespace("", MAIN_NS)
ET.register_namespace("r", DOC_REL_NS)


class WorkbookEditError(ValueError):
    """Raised when a workbook edit cannot be applied safely."""


def apply_workbook_edits(filename: str, content: bytes, changes: list[dict[str, Any]]) -> bytes:
    """Return an edited copy of an XLSX-family workbook."""
    clean_name = PurePath(filename or "workbook").name
    suffix = PurePath(clean_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise WorkbookEditError(
            "Workbook-preserving export supports XLSX, XLSM, XLTX and XLTM files. "
            "Legacy XLS and CSV files must be exported separately."
        )
    if not content:
        raise WorkbookEditError("The uploaded workbook is empty.")
    if not isinstance(changes, list) or len(changes) > MAX_CHANGES:
        raise WorkbookEditError(f"Provide between 0 and {MAX_CHANGES:,} cell changes.")
    if not zipfile.is_zipfile(BytesIO(content)):
        raise WorkbookEditError("This is not a valid modern Excel workbook.")

    source = BytesIO(content)
    output = BytesIO()
    try:
        with zipfile.ZipFile(source, "r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ARCHIVE_ENTRIES:
                raise WorkbookEditError("The workbook contains too many package entries.")
            if sum(item.file_size for item in infos) > MAX_UNCOMPRESSED_BYTES:
                raise WorkbookEditError("The expanded workbook exceeds the 250 MiB safety limit.")
            names = set(archive.namelist())
            if WORKBOOK_PART not in names or WORKBOOK_RELS_PART not in names:
                raise WorkbookEditError("The Excel package is missing its workbook definition.")

            workbook_xml = _mark_recalculate_on_open(archive.read(WORKBOOK_PART))
            sheet_parts = _worksheet_parts(
                workbook_xml, archive.read(WORKBOOK_RELS_PART), names
            )
            grouped: dict[str, list[dict[str, Any]]] = {}
            seen: set[tuple[str, str]] = set()
            for index, change in enumerate(changes):
                if not isinstance(change, dict):
                    raise WorkbookEditError(f"Change {index + 1} must be an object.")
                sheet_name = change.get("sheet")
                cell_ref = change.get("cell")
                if not isinstance(sheet_name, str) or sheet_name not in sheet_parts:
                    raise WorkbookEditError(f"Change {index + 1} refers to an unknown worksheet.")
                if not isinstance(cell_ref, str):
                    raise WorkbookEditError(f"Change {index + 1} has no valid cell reference.")
                _validate_cell_ref(cell_ref)
                key = (sheet_name, cell_ref.upper())
                if key in seen:
                    raise WorkbookEditError(f"Cell {sheet_name}!{cell_ref} appears more than once.")
                seen.add(key)
                if "value" not in change:
                    raise WorkbookEditError(f"Change {index + 1} is missing its value.")
                _validate_value(change["value"], index + 1)
                grouped.setdefault(sheet_name, []).append(
                    {"cell": cell_ref.upper(), "value": change["value"]}
                )

            styles_xml = archive.read("xl/styles.xml") if "xl/styles.xml" in names else None
            edited_parts: dict[str, bytes] = {WORKBOOK_PART: workbook_xml}
            for sheet_name, sheet_changes in grouped.items():
                part = sheet_parts[sheet_name]
                edited_parts[part] = _edit_worksheet(
                    archive.read(part), sheet_name, sheet_changes, styles_xml
                )

            with zipfile.ZipFile(output, "w") as rewritten:
                for info in infos:
                    payload = edited_parts.get(info.filename)
                    if payload is None:
                        payload = archive.read(info.filename)
                    rewritten.writestr(info, payload)
    except WorkbookEditError:
        raise
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError) as exc:
        raise WorkbookEditError(
            "The workbook package could not be edited safely. The source file was not changed."
        ) from exc

    result = output.getvalue()
    _verify_edited_workbook(result, grouped)
    return result



def _mark_recalculate_on_open(workbook_xml: bytes) -> bytes:
    """Ask Excel-compatible applications to refresh cached formula values on open.

    DataSense does not evaluate formulas. Preserve calcMode and other workbook
    settings, setting only the fullCalcOnLoad and forceFullCalc flags.
    """
    xml = workbook_xml.decode("utf-8")
    root = re.search(r"<(?:(?P<prefix>[A-Za-z_][\w.-]*):)?workbook\b", xml)
    if root is None:
        raise WorkbookEditError("The workbook definition has an invalid XML root.")
    prefix = (root.group("prefix") + ":") if root.group("prefix") else ""
    match = re.search(r"<" + re.escape(prefix) + r"calcPr\b[^>]*>", xml)
    if match:
        tag = match.group(0)
        for name in ("fullCalcOnLoad", "forceFullCalc"):
            attribute = re.search(r"\b" + name + r"\s*=\s*(['\"])(.*?)\1", tag)
            if attribute:
                tag = tag[:attribute.start()] + f'{name}="1"' + tag[attribute.end():]
            elif tag.rstrip().endswith("/>"):
                tag = tag.rstrip()[:-2] + f' {name}="1"/>'
            else:
                tag = tag[:-1] + f' {name}="1">'
        return (xml[:match.start()] + tag + xml[match.end():]).encode("utf-8")

    closing = "</" + prefix + "workbook>"
    # CT_Workbook sequence: calcPr precedes these elements; inserting just
    # before </workbook>/extLst can violate schema order when they exist.
    following = re.search(
        r"<" + re.escape(prefix)
        + r"(?:oleSize|customWorkbookViews|pivotCaches|smartTagPr|smartTagTypes"
        + r"|webPublishing|fileRecoveryPr|webPublishObjects|extLst)\b",
        xml,
    )
    position = following.start() if following else xml.rfind(closing)
    if position < 0:
        raise WorkbookEditError("The workbook definition is incomplete.")
    calc_tag = f'<{prefix}calcPr fullCalcOnLoad="1" forceFullCalc="1"/>'
    return (xml[:position] + calc_tag + xml[position:]).encode("utf-8")


def _worksheet_parts(workbook_xml: bytes, rels_xml: bytes, archive_names: set[str]) -> dict[str, str]:
    workbook_root = ET.fromstring(workbook_xml)
    rels_root = ET.fromstring(rels_xml)
    relationships = {
        item.attrib["Id"]: item.attrib["Target"]
        for item in rels_root.findall(f"{{{PKG_REL_NS}}}Relationship")
        if "Id" in item.attrib and "Target" in item.attrib
    }
    parts: dict[str, str] = {}
    sheets = workbook_root.find(f"{{{MAIN_NS}}}sheets")
    if sheets is None:
        raise WorkbookEditError("The workbook does not contain a worksheet list.")

    for sheet in sheets.findall(f"{{{MAIN_NS}}}sheet"):
        name = sheet.attrib.get("name", "")
        relationship_id = sheet.attrib.get(f"{{{DOC_REL_NS}}}id")
        target = relationships.get(relationship_id or "")
        if not name or not target:
            raise WorkbookEditError("The workbook contains an unresolved worksheet relationship.")
        part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(
            posixpath.join("xl", target)
        )
        if part not in archive_names:
            raise WorkbookEditError(f"Worksheet package part for '{name}' is missing.")
        parts[name] = part
    return parts


def _validate_cell_ref(cell_ref: str) -> None:
    if not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]{0,6}", cell_ref):
        raise WorkbookEditError(f"'{cell_ref}' is not a valid A1 cell reference.")
    try:
        row, column = coordinate_to_tuple(cell_ref.upper())
    except ValueError as exc:
        raise WorkbookEditError(f"'{cell_ref}' is not a valid A1 cell reference.") from exc
    if row > 1_048_576 or column > 16_384:
        raise WorkbookEditError(f"'{cell_ref}' is outside Excel's worksheet limits.")


MAX_CELL_TEXT_LENGTH = 32_767  # Excel's per-cell character limit
# Excel stores numbers as IEEE-754 doubles and displays at most 15 significant
# digits; a larger integer would be silently rounded on open, so reject it
# instead of writing a value Excel cannot represent exactly.
MAX_EXACT_INTEGER = 999_999_999_999_999  # largest 15-digit integer


def _validate_value(value: Any, index: int) -> None:
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, str):
        if len(value) > MAX_CELL_TEXT_LENGTH:
            raise WorkbookEditError(
                f"Change {index} text is {len(value):,} characters; Excel cells "
                f"hold at most {MAX_CELL_TEXT_LENGTH:,} characters."
            )
        for char in value:
            code = ord(char)
            # XML 1.0 forbids most C0 controls, lone surrogates and U+FFFE/U+FFFF;
            # writing them would produce a workbook Excel refuses to open.
            if (code < 0x20 and char not in "\t\n\r") or 0xD800 <= code <= 0xDFFF or code in (0xFFFE, 0xFFFF):
                raise WorkbookEditError(
                    f"Change {index} text contains a control character "
                    f"(U+{code:04X}) that cannot be stored in an Excel cell."
                )
        return
    if isinstance(value, int):
        if abs(value) > MAX_EXACT_INTEGER:
            raise WorkbookEditError(
                f"Change {index} integer has more than 15 significant digits; "
                "Excel would silently round it. Send it as text to preserve it exactly."
            )
        return
    if isinstance(value, float) and isfinite(value):
        return
    raise WorkbookEditError(
        f"Change {index} must contain text, a finite number, a boolean or a blank value."
    )


def _edit_worksheet(worksheet_xml: bytes, sheet_name: str, changes: list[dict[str, Any]], styles_xml: bytes | None = None) -> bytes:
    """Patch worksheet cell fragments without reserializing its namespace map."""
    from xml.sax.saxutils import escape

    xml = worksheet_xml.decode("utf-8")
    root_match = re.search(r"<(?:(?P<prefix>[A-Za-z_][\w.-]*):)?worksheet\b", xml)
    if root_match is None:
        raise WorkbookEditError(f"Worksheet '{sheet_name}' has an invalid XML root.")
    prefix = (root_match.group("prefix") + ":") if root_match.group("prefix") else ""
    sheet_data_open = re.search(r"<" + re.escape(prefix) + r"sheetData\b[^>]*>", xml)
    if sheet_data_open is None:
        raise WorkbookEditError(f"Worksheet '{sheet_name}' has no editable sheet data.")
    sheet_data_close_tag = "</" + prefix + "sheetData>"
    if xml.find(sheet_data_close_tag, sheet_data_open.end()) < 0 and not sheet_data_open.group(0).rstrip().endswith("/>"):
        raise WorkbookEditError(f"Worksheet '{sheet_name}' has an incomplete sheet data section.")

    protection = re.search(r"<" + re.escape(prefix) + r"sheetProtection\b([^>]*)>", xml)
    sheet_protected = bool(protection) and not re.search(
        r"\bsheet\s*=\s*(['\"])(?:0|false)\1", protection.group(1), re.IGNORECASE
    )
    unlocked_styles = _unlocked_style_indexes(styles_xml) if sheet_protected else set()

    formula_ranges = _xml_reference_ranges(
        xml, prefix, "f", allow_formula_range=True
    )
    merged_ranges = _xml_reference_ranges(
        xml, prefix, "mergeCell", allow_formula_range=False
    )

    def cell_payload(value: Any) -> tuple[str, str]:
        if value is None:
            return "", ""
        if isinstance(value, str):
            preserve = ' xml:space="preserve"' if value[:1].isspace() or value[-1:].isspace() else ""
            return ' t="inlineStr"', f"<{prefix}is><{prefix}t{preserve}>{escape(value)}</{prefix}t></{prefix}is>"
        if isinstance(value, bool):
            return ' t="b"', f"<{prefix}v>{'1' if value else '0'}</{prefix}v>"
        return "", f"<{prefix}v>{value}</{prefix}v>"

    def update_row(source_xml: str, row_number: int, cell_ref: str, value: Any) -> str:
        row_pattern = re.compile(
            r"<" + re.escape(prefix) + r"row\b(?=[^>]*\br\s*=\s*['\"]"
            + str(row_number) + r"['\"])[^>]*>"
        )
        row_match = row_pattern.search(source_xml)
        new_type, new_payload = cell_payload(value)

        if row_match is None:
            # Create a missing row inside sheetData, keeping ascending row order.
            data_match = re.search(r"<" + re.escape(prefix) + r"sheetData\b[^>]*>", source_xml)
            if data_match is None:
                raise WorkbookEditError(f"Worksheet '{sheet_name}' has no sheet data.")
            data_tag = data_match.group(0)
            if data_tag.rstrip().endswith("/>"):
                expanded_tag = re.sub(r"/\s*>$", ">", data_tag)
                row_xml = (
                    f'<{prefix}row r="{row_number}"><{prefix}c r="{cell_ref}"{new_type}>'
                    f"{new_payload}</{prefix}c></{prefix}row>"
                )
                return source_xml[:data_match.start()] + expanded_tag + row_xml + sheet_data_close_tag + source_xml[data_match.end():]
            data_close = source_xml.find(sheet_data_close_tag, data_match.end())
            if data_close < 0:
                raise WorkbookEditError(f"Worksheet '{sheet_name}' has an incomplete sheet data section.")
            rows = re.compile(
                r"<" + re.escape(prefix) + r"row\b(?=[^>]*\br\s*=\s*['\"](\d+)['\"])[^>]*>"
            )
            insert_at = data_close
            for candidate in rows.finditer(source_xml, data_match.end(), data_close):
                if int(candidate.group(1)) > row_number:
                    insert_at = candidate.start()
                    break
            row_xml = (
                f'<{prefix}row r="{row_number}"><{prefix}c r="{cell_ref}"{new_type}>'
                f"{new_payload}</{prefix}c></{prefix}row>"
            )
            return source_xml[:insert_at] + row_xml + source_xml[insert_at:]

        open_tag = row_match.group(0)
        row_self_closing = open_tag.rstrip().endswith("/>")
        if row_self_closing:
            row_body = ""
            row_close_end = row_match.end()
            close_tag = ""
            open_tag = re.sub(r"/\s*>$", ">", open_tag)
        else:
            close_tag = "</" + prefix + "row>"
            row_close_start = source_xml.find(close_tag, row_match.end())
            if row_close_start < 0:
                raise WorkbookEditError(f"Worksheet '{sheet_name}' has an incomplete row.")
            row_body = source_xml[row_match.end():row_close_start]
            row_close_end = row_close_start + len(close_tag)

        cell_pattern = re.compile(
            r"<" + re.escape(prefix) + r"c\b(?=[^>]*\br\s*=\s*['\"]"
            + re.escape(cell_ref) + r"['\"])[^>]*>",
            re.IGNORECASE,
        )
        cell_match = cell_pattern.search(row_body)
        if cell_match is not None:
            cell_open = cell_match.group(0)
            cell_self_closing = cell_open.rstrip().endswith("/>")
            if cell_self_closing:
                cell_body = ""
                cell_end = cell_match.end()
            else:
                cell_close = "</" + prefix + "c>"
                cell_body_end = row_body.find(cell_close, cell_match.end())
                if cell_body_end < 0:
                    raise WorkbookEditError(f"Cell {sheet_name}!{cell_ref} has invalid XML.")
                cell_body = row_body[cell_match.end():cell_body_end]
                cell_end = cell_body_end + len(cell_close)

            if re.search(r"<" + re.escape(prefix) + r"f(?:\s|>)", cell_body):
                raise WorkbookEditError(
                    f"Formula cell {sheet_name}!{cell_ref} is protected. "
                    "Edit an input cell instead of overwriting a formula."
                )

            extension = re.search(
                r"<" + re.escape(prefix) + r"extLst\b.*?</" + re.escape(prefix) + r"extLst\s*>",
                cell_body,
                re.DOTALL,
            )
            extension_xml = extension.group(0) if extension else ""
            clean_open = re.sub(r"\s+t\s*=\s*(?:\"[^\"]*\"|'[^']*')", "", cell_open)
            clean_open = re.sub(r"/\s*>$", ">", clean_open)
            clean_open = clean_open[:-1] + new_type + ">"
            new_cell = clean_open + new_payload + extension_xml + "</" + prefix + "c>"
            row_body = row_body[:cell_match.start()] + new_cell + row_body[cell_end:]
        else:
            new_cell = (
                f'<{prefix}c r="{cell_ref}"{new_type}>{new_payload}</{prefix}c>'
            )
            next_cell = re.compile(
                r"<" + re.escape(prefix) + r"c\b(?=[^>]*\br\s*=\s*['\"]([A-Z]+)"
                + str(row_number) + r"['\"])[^>]*>"
            )
            insert_at = len(row_body)
            extension_match = re.search(
                r"<" + re.escape(prefix) + r"extLst\b", row_body
            )
            if extension_match:
                insert_at = extension_match.start()
            for candidate in next_cell.finditer(row_body):
                candidate_column = column_index_from_string(candidate.group(1))
                if candidate_column > coordinate_to_tuple(cell_ref)[1]:
                    insert_at = min(insert_at, candidate.start())
                    break
            row_body = row_body[:insert_at] + new_cell + row_body[insert_at:]

        new_row = open_tag + row_body + close_tag
        return source_xml[:row_match.start()] + new_row + source_xml[row_close_end:]

    for change in changes:
        if sheet_protected and not _cell_is_unlocked(xml, prefix, change["cell"], unlocked_styles):
            raise WorkbookEditError(
                f"Cell {sheet_name}!{change['cell']} is locked on a protected sheet. "
                "Unprotect the sheet in Excel or edit an unlocked input cell."
            )
        row_number, column_number = coordinate_to_tuple(change["cell"])
        for min_col, min_row, max_col, max_row in formula_ranges:
            if min_col <= column_number <= max_col and min_row <= row_number <= max_row:
                raise WorkbookEditError(
                    f"Cell {sheet_name}!{change['cell']} belongs to an array/shared formula range. "
                    "Edit an input cell outside the formula range."
                )
        for min_col, min_row, max_col, max_row in merged_ranges:
            if min_col <= column_number <= max_col and min_row <= row_number <= max_row:
                if (column_number, row_number) != (min_col, min_row):
                    raise WorkbookEditError(
                        f"Cell {sheet_name}!{change['cell']} is part of a merged range. "
                        "Only the top-left cell of a merged range can be edited."
                    )
        xml = update_row(xml, row_number, change["cell"], change["value"])

    return _refresh_dimension(xml, prefix, changes).encode("utf-8")


def _xml_reference_ranges(
    worksheet_xml: str,
    prefix: str,
    tag_name: str,
    allow_formula_range: bool,
) -> list[tuple[int, int, int, int]]:
    """Read formula or merged-cell references without reserializing worksheet XML."""
    tag_pattern = re.compile(
        r"<" + re.escape(prefix) + re.escape(tag_name) + r"\b([^>]*)>"
    )
    ranges: list[tuple[int, int, int, int]] = []
    for match in tag_pattern.finditer(worksheet_xml):
        attributes = match.group(1)
        reference = re.search(r"\bref\s*=\s*(['\"])(.*?)\1", attributes)
        if not reference:
            continue
        try:
            bounds = range_boundaries(reference.group(2))
        except ValueError:
            continue
        if not all(bounds):
            continue
        min_col, min_row, max_col, max_row = bounds
        if allow_formula_range or min_col != max_col or min_row != max_row:
            ranges.append((min_col, min_row, max_col, max_row))
    return ranges


def _unlocked_style_indexes(styles_xml: bytes | None) -> set[int]:
    """cellXfs indexes whose protection explicitly unlocks the cell."""
    if not styles_xml:
        return set()
    try:
        root = ET.fromstring(styles_xml)
    except ET.ParseError:
        return set()
    cell_xfs = root.find(f"{{{MAIN_NS}}}cellXfs")
    if cell_xfs is None:
        return set()
    unlocked = set()
    for index, xf in enumerate(cell_xfs.findall(f"{{{MAIN_NS}}}xf")):
        protection = xf.find(f"{{{MAIN_NS}}}protection")
        if protection is not None and protection.attrib.get("locked") in {"0", "false"}:
            unlocked.add(index)
    return unlocked


def _cell_is_unlocked(xml: str, prefix: str, cell_ref: str, unlocked_styles: set[int]) -> bool:
    match = re.search(
        r"<" + re.escape(prefix) + r"c\b(?=[^>]*\br\s*=\s*['\"]"
        + re.escape(cell_ref) + r"['\"])([^>]*)>",
        xml, re.IGNORECASE,
    )
    if not match:
        return False  # a new cell on a protected sheet is locked by default
    style = re.search(r"\bs\s*=\s*['\"](\d+)['\"]", match.group(1))
    return bool(style) and int(style.group(1)) in unlocked_styles


def _refresh_dimension(xml: str, prefix: str, changes: list[dict[str, Any]]) -> str:
    """Grow <dimension> to cover edited cells so readers that trust it
    do not miss new rows/columns."""
    from openpyxl.utils.cell import get_column_letter

    match = re.search(r"<" + re.escape(prefix) + r"dimension\b[^>]*\bref\s*=\s*(['\"])(.*?)\1[^>]*/>", xml)
    if not match:
        return xml
    try:
        bounds = range_boundaries(match.group(2))
    except ValueError:
        return xml
    if not all(bounds):
        return xml
    min_col, min_row, max_col, max_row = bounds
    for change in changes:
        row, col = coordinate_to_tuple(change["cell"])
        min_col, max_col = min(min_col, col), max(max_col, col)
        min_row, max_row = min(min_row, row), max(max_row, row)
    ref = f"{get_column_letter(min_col)}{min_row}:{get_column_letter(max_col)}{max_row}"
    tag = re.sub(r"\bref\s*=\s*(['\"]).*?\1", f'ref="{ref}"', match.group(0), count=1)
    return xml[:match.start()] + tag + xml[match.end():]


def _verify_edited_workbook(content: bytes, grouped: dict[str, list[dict[str, Any]]]) -> None:
    """Re-open the edited package and confirm every change landed.

    Export must never claim success on a workbook that does not parse or
    does not contain the requested values.
    """
    if not grouped:
        return
    try:
        from openpyxl import load_workbook

        workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
        try:
            for sheet_name, changes in grouped.items():
                sheet = workbook[sheet_name]
                for change in changes:
                    actual = sheet[change["cell"]].value
                    expected = change["value"]
                    if isinstance(expected, float) and expected.is_integer():
                        expected = int(expected)
                    if actual != expected and not (actual is None and expected in (None, "")):
                        raise WorkbookEditError(
                            f"Export verification failed for {sheet_name}!{change['cell']}: "
                            "the edited copy does not contain the requested value."
                        )
        finally:
            workbook.close()
    except WorkbookEditError:
        raise
    except Exception as exc:
        raise WorkbookEditError(
            "Export verification failed: the edited workbook could not be re-opened. "
            "The source file was not changed."
        ) from exc
