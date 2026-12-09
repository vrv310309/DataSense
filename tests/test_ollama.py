import pandas as pd
import pytest

from datasense.ollama import OllamaError, _local_base_url, dataframe_context


def test_local_ollama_url_accepts_loopback():
    assert _local_base_url("http://localhost:11434/") == "http://localhost:11434"
    assert _local_base_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"


@pytest.mark.parametrize("url", [
    "https://example.com",
    "http://192.168.1.10:11434",
    "file:///etc/passwd",
])
def test_ollama_url_rejects_non_local_endpoints(url):
    with pytest.raises(OllamaError):
        _local_base_url(url)


def test_dataframe_context_contains_schema_and_limited_sample():
    frame = pd.DataFrame({"amount": range(20), "region": ["west"] * 20})
    context = dataframe_context(frame, sample_rows=3)
    assert "amount" in context
    assert "NUMERIC SUMMARY STATISTICS" in context
    assert "west" in context
