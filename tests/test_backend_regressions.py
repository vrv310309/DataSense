"""Regression tests for backend bugs found in the 2026-12-23 repo review."""
from __future__ import annotations

from inspect import iscoroutinefunction
from io import BytesIO
import zipfile

from fastapi.testclient import TestClient
from openpyxl import Workbook
import pandas as pd
import pytest

from backend.datasense_api import main as api_main
from backend.datasense_api.finance.columns import normalize_columns
from backend.datasense_api.finance.validation import check_trading_calendar, validate_market_data
from backend.datasense_api.workbook_edits import WorkbookEditError, apply_workbook_edits
from backend.datasense_api.workbooks import WorkbookInspectionError, inspect_workbook
from datasense import ollama
from datasense.engine import normalize_columns as engine_normalize_columns, outlier_report
from datasense.ollama import OllamaError, _local_base_url


def make_workbook() -> bytes:
    workbook = Workbook()
    workbook.active.title = "Model"
    workbook.active["A1"] = 1
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


# 1. Export must not emit corrupt workbooks ---------------------------------

@pytest.mark.parametrize("value", [
    "bad\x00\x07text",          # XML-illegal control characters
    "lone\ud800surrogate",
    "x" * 32_768,               # over Excel's per-cell limit
    10**400,                    # far beyond Excel's 15 significant digits
    1_000_000_000_000_000,      # 16 digits: would be silently rounded
    float("inf"),
    float("nan"),
])
def test_export_rejects_values_excel_cannot_store(value):
    with pytest.raises(WorkbookEditError):
        apply_workbook_edits("m.xlsx", make_workbook(),
                             [{"sheet": "Model", "cell": "A1", "value": value}])


@pytest.mark.parametrize("value", ["ok\ttext\n", "x" * 32_767, 999_999_999_999_999, -5, 1.5, True, None])
def test_export_accepts_boundary_values(value):
    edited = apply_workbook_edits("m.xlsx", make_workbook(),
                                  [{"sheet": "Model", "cell": "A1", "value": value}])
    assert zipfile.is_zipfile(BytesIO(edited))


# 2/3. Finance routes and validation -----------------------------------------

client = TestClient(api_main.app, raise_server_exceptions=False)
RECORDS = [{"ticker": "ABC", "date": "2026-01-02", "close": 10.0}]


def test_garbage_calendar_is_422_not_500():
    response = client.post("/api/finance/validate",
                           json={"records": RECORDS, "calendar": ["garbage"]})
    assert response.status_code == 422


def test_garbage_mixed_into_calendar_is_not_silently_dropped():
    response = client.post("/api/finance/validate",
                           json={"records": RECORDS, "calendar": ["2026-01-02", "garbage"]})
    assert response.status_code == 422


def test_calendar_uses_the_records_date_order():
    response = client.post("/api/finance/validate", json={
        "records": [{"ticker": "ABC", "date": "02/01/2026", "close": 10.0}],
        "calendar": ["02/01/2026"],
        "date_order": "dmy",
    })
    assert response.status_code == 200
    assert response.json()["trading_calendar"]["metrics"]["non_session_rows"] == 0


def test_calendar_serials_use_date1904():
    frame = pd.DataFrame({"ticker": ["ABC"], "date": ["2026-01-01"]})
    result = check_trading_calendar(frame, [46023 - 1462], date1904=True)
    assert result["metrics"]["calendar_sessions"] == 1
    assert result["metrics"]["non_session_rows"] == 0


def test_duplicate_headers_first_match_wins():
    frame = pd.DataFrame({"Close": [111], "Close Price": [222], "close": [333]})
    renamed, mapping = normalize_columns(frame)
    assert list(renamed.columns).count("close") == 1
    assert renamed["close"].iloc[0] == 111
    assert mapping == {"Close": "close"}


@pytest.mark.parametrize("close", [0, 0.0, -1.5, True, False])
def test_zero_negative_and_boolean_close_are_flagged(close):
    frame = pd.DataFrame({"ticker": ["ABC"], "date": ["2026-01-02"], "close": [close]})
    result = validate_market_data(frame)
    assert result["valid"] is False


# 4. Inspect zip-expansion limits --------------------------------------------

def test_inspect_rejects_zip_bomb_member():
    output = BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"\x00" * (5 * 1024 * 1024))
    with pytest.raises(WorkbookInspectionError, match="compression ratio"):
        inspect_workbook("bomb.xlsx", output.getvalue())


# 5. Sync routes / honest health capabilities --------------------------------

def test_workbook_routes_are_sync_so_they_run_in_the_threadpool():
    from backend.datasense_api import audit_routes
    assert not iscoroutinefunction(api_main.inspect_uploaded_workbook)
    assert not iscoroutinefunction(api_main.export_edited_workbook)
    assert not iscoroutinefunction(audit_routes.audit_uploaded_workbook)
    assert not iscoroutinefunction(audit_routes.trace_workbook_cell)


def test_health_does_not_advertise_dead_point_in_time_code():
    capabilities = client.get("/api/health").json()["capabilities"]
    assert "point-in-time-market-data" not in capabilities


def test_inspect_and_export_still_work_over_http():
    content = make_workbook()
    response = client.post("/api/workbooks/inspect",
                           files={"file": ("m.xlsx", content)})
    assert response.status_code == 200
    response = client.post(
        "/api/workbooks/export",
        files={"file": ("m.xlsx", content)},
        data={"changes": '[{"sheet": "Model", "cell": "A1", "value": 42}]'},
    )
    assert response.status_code == 200
    assert zipfile.is_zipfile(BytesIO(response.content))


# 6. Engine -------------------------------------------------------------------

def test_engine_normalize_columns_never_duplicates():
    frame = pd.DataFrame([[1, 2, 3]], columns=["A", "A_2", "A"])
    assert engine_normalize_columns(frame).columns.tolist() == ["A", "A_2", "A_3"]


def test_outlier_report_rejects_unknown_method():
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 100.0]})
    with pytest.raises(ValueError, match="Unknown outlier method"):
        outlier_report(frame, method="banana")
    assert not outlier_report(frame, method="Z-score").empty


# 7. Ollama -------------------------------------------------------------------

@pytest.mark.parametrize("url", [
    "http://user:pass@localhost:11434",
    "http://localhost:2375/v1.24/containers/abc",
    "http://localhost:11434/api?x=1",
])
def test_ollama_url_rejects_credentials_and_paths(url):
    with pytest.raises(OllamaError):
        _local_base_url(url)


class _FakeResponse:
    def __init__(self, payload=None, json_error=False):
        self._payload = payload
        self._json_error = json_error

    def raise_for_status(self):
        pass

    def json(self):
        if self._json_error:
            raise ValueError("not json")
        return self._payload


@pytest.mark.parametrize("payload", [["not", "a", "dict"], {"models": "nope"}, None])
def test_list_models_malformed_payload_raises_ollama_error(monkeypatch, payload):
    monkeypatch.setattr(ollama.requests, "get", lambda *a, **k: _FakeResponse(payload))
    with pytest.raises(OllamaError):
        ollama.list_models()


def test_list_models_non_json_raises_ollama_error(monkeypatch):
    monkeypatch.setattr(ollama.requests, "get", lambda *a, **k: _FakeResponse(json_error=True))
    with pytest.raises(OllamaError):
        ollama.list_models()


@pytest.mark.parametrize("payload", [["x"], {"message": "text"}, {"message": {"content": 3}}, {}])
def test_ask_dataset_malformed_payload_raises_ollama_error(monkeypatch, payload):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _FakeResponse(payload))
    with pytest.raises(OllamaError):
        ollama.ask_dataset(pd.DataFrame({"x": [1]}), "q?", "model")


def test_ask_dataset_non_json_raises_ollama_error(monkeypatch):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _FakeResponse(json_error=True))
    with pytest.raises(OllamaError):
        ollama.ask_dataset(pd.DataFrame({"x": [1]}), "q?", "model")
