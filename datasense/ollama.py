"""Optional local Ollama integration. No cloud provider is called by this module."""
from __future__ import annotations

from urllib.parse import urlparse

import pandas as pd
import requests


class OllamaError(RuntimeError):
    pass


def _local_base_url(base_url: str) -> str:
    value = base_url.strip().rstrip("/")
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise OllamaError("For privacy, DataSense only connects to an Ollama server on this computer (localhost).")
    if parsed.username or parsed.password:
        raise OllamaError("The Ollama URL must not contain credentials.")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        # A path would let the "Ollama" URL point at some other local HTTP
        # service (e.g. http://localhost:2375/v1.24/containers/...).
        raise OllamaError("The Ollama URL must be just a host and port, with no path, query or fragment.")
    return value


def list_models(base_url: str = "http://localhost:11434") -> list[str]:
    base = _local_base_url(base_url)
    try:
        response = requests.get(f"{base}/api/tags", timeout=5)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise OllamaError(f"Could not reach Ollama: {exc}") from exc
    except ValueError as exc:  # non-JSON body
        raise OllamaError("Ollama returned a response that was not valid JSON.") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("models", []), list):
        raise OllamaError("Ollama returned an unexpected model-list response.")
    return sorted(
        model["name"]
        for model in payload.get("models", [])
        if isinstance(model, dict) and isinstance(model.get("name"), str) and model["name"]
    )


def dataframe_context(frame: pd.DataFrame, sample_rows: int = 8) -> str:
    numeric = frame.select_dtypes(include="number")
    schema = [{"column": str(col), "dtype": str(frame[col].dtype), "missing": int(frame[col].isna().sum()), "unique": int(frame[col].nunique(dropna=True))} for col in frame.columns]
    summary = numeric.describe().round(3).to_dict() if not numeric.empty else {}
    sample = frame.head(max(0, min(sample_rows, 12))).replace({float("nan"): None}).to_dict(orient="records")
    return (
        "DATASET SCHEMA (column names, types, missing counts, unique counts):\n"
        f"{schema}\n\nNUMERIC SUMMARY STATISTICS:\n{summary}\n\n"
        "SMALL ROW SAMPLE (may contain user data; this request stays on the local Ollama server):\n"
        f"{sample}"
    )


def ask_dataset(
    frame: pd.DataFrame,
    question: str,
    model: str,
    base_url: str = "http://localhost:11434",
) -> str:
    base = _local_base_url(base_url)
    prompt = dataframe_context(frame)
    try:
        response = requests.post(
            f"{base}/api/chat",
            json={
                "model": model,
                "stream": False,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are DataSense, a careful data analyst. Use only the supplied dataset context. "
                            "Distinguish observed facts from hypotheses, never invent statistics, explain limitations, "
                            "and suggest practical next analysis steps. Format answers with concise headings and bullets."
                        ),
                    },
                    {"role": "user", "content": f"{prompt}\n\nQUESTION:\n{question}"},
                ],
                "options": {"temperature": 0.2},
            },
            timeout=(5, 180),
        )
        response.raise_for_status()
        payload = response.json()
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise OllamaError("Ollama returned an unexpected chat response.")
        answer = content.strip()
        if not answer:
            raise OllamaError("Ollama returned an empty response.")
        return answer
    except OllamaError:
        raise
    except ValueError as exc:  # non-JSON body
        raise OllamaError("Ollama returned a response that was not valid JSON.") from exc
    except requests.Timeout as exc:
        raise OllamaError("Ollama took too long to respond. Try a smaller model or a shorter question.") from exc
    except requests.RequestException as exc:
        raise OllamaError(f"Ollama request failed: {exc}") from exc
