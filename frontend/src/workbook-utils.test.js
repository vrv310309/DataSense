import { describe, expect, it } from "vitest";
import { coerceValue, escapeCsvCell, uniqueHeaders } from "./workbook-utils.js";

describe("uniqueHeaders", () => {
  it("de-duplicates repeated headers visibly", () => {
    expect(uniqueHeaders(["A", "A", "A"], 3)).toEqual(["A", "A_1", "A_2"]);
  });
  it("renames __proto__ so values are not swallowed", () => {
    expect(uniqueHeaders(["__proto__"], 1)).toEqual(["__proto__ (renamed)"]);
  });
  it("fills blank headers and extends past the header row", () => {
    expect(uniqueHeaders(["", null], 4)).toEqual(["Column 1", "Column 2", "Column 3", "Column 4"]);
  });
});

describe("escapeCsvCell", () => {
  it.each(["=2+2", "+SUM(A1)", "-2+3", "@SUM(1)", " =HYPERLINK(1)", "\t=cmd"])(
    "neutralises formula-like text %j", (value) => {
      expect(escapeCsvCell(value)).toBe("'" + value);
    });
  it("leaves safe text and numbers untouched", () => {
    expect(escapeCsvCell("Revenue")).toBe("Revenue");
    expect(escapeCsvCell(-5)).toBe(-5);
    expect(escapeCsvCell(null)).toBe(null);
  });
});

describe("coerceValue", () => {
  it("stores typed numbers as numbers (the PR #16 \\d regression)", () => {
    expect(coerceValue("1234.5", null, "", false)).toBe(1234.5);
    expect(coerceValue("-42", 0, "", false)).toBe(-42);
    expect(coerceValue("1,234", null, "", false)).toBe(1234);
    expect(coerceValue("1e3", null, "", false)).toBe(1000);
  });
  it("preserves leading-zero identifiers as text", () => {
    expect(coerceValue("007", null, "", false)).toBe("007");
  });
  it("handles percent input under a percent format", () => {
    expect(coerceValue("25%", null, "0.00%", false)).toBe(0.25);
  });
  it("converts ISO dates under a date format to Excel serials", () => {
    expect(coerceValue("2026-01-01", null, "yyyy-mm-dd", false)).toBe(46023);
    expect(coerceValue("2026-01-01", null, "yyyy-mm-dd", true)).toBe(44561);
  });
  it("coerces booleans and blanks", () => {
    expect(coerceValue("yes", true, "", false)).toBe(true);
    expect(coerceValue("no", true, "", false)).toBe(false);
    expect(coerceValue("", 5, "", false)).toBe(null);
  });
  it("leaves non-numeric text alone", () => {
    expect(coerceValue("n/a", null, "", false)).toBe("n/a");
  });
});
