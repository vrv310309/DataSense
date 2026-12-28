from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from datasense.engine import add_derived_column, automatic_insights, clean_frame, column_profile, normalize_columns, outlier_report, sanitize_frame_for_export, quality_summary, top_correlations
from datasense.ollama import OllamaError, ask_dataset, list_models

st.set_page_config(page_title="DataSense — Analytics workspace", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;1,400&display=swap');
:root{--ink:#e9e7d8;--muted:#9ca99a;--deep:#081c1d;--teal:#6f9280;--moss:#b9c69d;--line:rgba(204,215,188,.16)}
html,body,[class*="css"]{font-family:'Manrope',sans-serif;color:var(--ink)}
.stApp{background:radial-gradient(ellipse at 50% -12%,#24453c 0%,#102b29 34%,#081c1d 72%);color:var(--ink)}
.block-container{max-width:1600px;padding:1.1rem clamp(1rem,3vw,3.2rem) 4rem}
[data-testid="stHeader"]{background:rgba(8,28,29,.78)}
[data-testid="stToolbar"]{right:1rem}
section[data-testid="stSidebar"]{background:#0b2222;border-right:1px solid var(--line)}
section[data-testid="stSidebar"] *{color:#e9e7d8}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:rgba(194,208,174,.07);border:1px dashed rgba(194,208,174,.34);border-radius:3px}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{color:#102b29;background:#c4cda9}
h1,h2,h3,h4{font-family:'Playfair Display',serif!important;font-weight:400!important;letter-spacing:-.035em;color:#eeecdf}
h1{font-size:clamp(2rem,3vw,3rem)!important}
h2{font-size:2rem!important}
h3{font-size:1.45rem!important}
p,li{color:#b6c0b0}
code,[data-testid="stMetricValue"],.mono{font-family:'DM Mono',monospace!important}
.brand-kicker,.section-label{font:500 .65rem 'DM Mono',monospace;letter-spacing:.2em;text-transform:uppercase;color:#bdc99f}
.glass-card{background:rgba(195,211,185,.055);border:0;border-top:1px solid rgba(205,216,191,.26);border-radius:0;padding:1.15rem .3rem;box-shadow:none;backdrop-filter:none}
.metric-label{font:10px 'DM Mono',monospace;letter-spacing:.16em;text-transform:uppercase;color:#a9b7a1}
.metric-value{font:400 2rem 'Playfair Display',serif;color:#e7e7d5;margin-top:.35rem}
.metric-note{font:10px 'DM Mono',monospace;color:#8f9f91;margin-top:.3rem}
div[data-testid="stTabs"]{border-bottom:1px solid var(--line)}
div[data-testid="stTabs"] button[role="tab"]{border-radius:0;padding:.85rem .8rem;margin-right:.8rem;background:transparent;border:0;border-bottom:1px solid transparent;color:#9ba99b;font:10px 'DM Mono',monospace;letter-spacing:.1em;text-transform:uppercase}
div[data-testid="stTabs"] button[aria-selected="true"]{background:transparent;border-bottom:1px solid #c2cda6;color:#e8eadb;font-weight:500}
div[data-testid="stTabs"] button:hover{background:rgba(194,208,174,.06);color:#e8eadb}
.stButton>button,.stDownloadButton>button{border:1px solid rgba(195,208,177,.4);border-radius:2px;background:rgba(194,208,174,.1);color:#e8eadb;font:10px 'DM Mono',monospace;letter-spacing:.1em;text-transform:uppercase;padding:.7rem 1rem;box-shadow:none;transition:background .25s ease,border-color .25s ease,transform .25s ease}
.stButton>button:hover,.stDownloadButton>button:hover{color:#fff;background:rgba(194,208,174,.2);border-color:#c2cda6;transform:translateY(-2px);box-shadow:none}
.stButton>button:active,.stDownloadButton>button:active{transform:translateY(0)}
.stButton>button:focus-visible{outline:2px solid #c2cda6;outline-offset:3px}
[data-testid="stMetric"],[data-testid="stDataFrame"],[data-testid="stPlotlyChart"]{background:rgba(194,208,174,.035);border:1px solid rgba(194,208,174,.12);border-radius:2px;overflow:hidden;box-shadow:none}
[data-testid="stDataFrame"]{color:#e8eadb}
[data-testid="stTextInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input{border-radius:2px;background:rgba(194,208,174,.06);color:#f0eddf;border-color:rgba(194,208,174,.22)}
[data-testid="stRadio"] label,[data-testid="stCheckbox"] label{color:#c2cbb9}
hr{border-color:var(--line)}
.stCaption,small{color:#93a293!important}
.footer{color:#75887c;font:9px 'DM Mono',monospace;letter-spacing:.17em;border-top:1px solid var(--line);padding-top:1rem;margin-top:2.5rem}
[data-testid="stAlert"]{background:rgba(194,208,174,.07);border:1px solid var(--line);border-radius:2px;color:#e8eadb}
@media(max-width:700px){.block-container{padding-top:.6rem}div[data-testid="stTabs"] button[role="tab"]{padding:.7rem .35rem;margin-right:.2rem;font-size:8px}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False, max_entries=8)
def parse_dataset(file_bytes: bytes, filename: str) -> pd.DataFrame:
    buffer = BytesIO(file_bytes)
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(buffer, low_memory=False)
        except UnicodeDecodeError:
            buffer.seek(0)
            return pd.read_csv(buffer, encoding="latin-1", low_memory=False)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(buffer)
    raise ValueError("Upload a CSV or Excel workbook.")


@st.cache_data(show_spinner=False, max_entries=10)
def make_excel_report(data: pd.DataFrame, profile: pd.DataFrame, correlations: pd.DataFrame, anomalies: pd.DataFrame, notes: str) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        sanitize_frame_for_export(data).to_excel(writer, sheet_name="Data", index=False)
        sanitize_frame_for_export(profile).to_excel(writer, sheet_name="Column profile", index=False)
        sanitize_frame_for_export(data.describe(include="all").transpose()).to_excel(writer, sheet_name="Statistics")
        sanitize_frame_for_export(correlations).to_excel(writer, sheet_name="Correlations", index=False)
        sanitize_frame_for_export(anomalies).to_excel(writer, sheet_name="Anomaly screening", index=False)
        sanitize_frame_for_export(pd.DataFrame({"Analysis notes": notes.splitlines() if notes else ["No notes added."]})).to_excel(writer, sheet_name="Notes", index=False)
    return output.getvalue()


def chart_theme(fig):
    fig.update_layout(template="plotly_white", paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="rgba(255,255,255,0)",
        font={"family": "Space Grotesk, sans-serif", "color": "#2B5364"}, margin={"l": 18, "r": 18, "t": 58, "b": 18},
        colorway=["#2B5364", "#B34A4A", "#9eafa0", "#d2ad72", "#6f8790"], hoverlabel={"bgcolor": "#172c35", "font": {"color": "#ffffff"}})
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="rgba(43,83,100,.09)", zeroline=False)
    return fig


def metric(label: str, value: str, note: str):
    st.markdown(f'<div class="glass-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)


def apply_filter(frame: pd.DataFrame, column: str, mode: str, value: str, low: float | None, high: float | None) -> pd.DataFrame:
    series = frame[column]
    if mode == "Contains":
        return frame[series.astype("string").str.contains(value, case=False, regex=False, na=False)]
    if mode == "Equals":
        return frame[series.astype("string").str.casefold() == value.casefold()]
    numeric = pd.to_numeric(series, errors="coerce")
    if mode == "Greater than":
        return frame[numeric > low]
    if mode == "Less than":
        return frame[numeric < low]
    if mode == "Between":
        return frame[numeric.between(low, high)]
    return frame


with st.sidebar:
    st.markdown('<div style="padding:.5rem 0 1.2rem"><span class="pixel"></span><span style="font-size:1.3rem;font-weight:700;letter-spacing:-.06em">DataSense</span><div style="font:.65rem DM Mono,monospace;opacity:.68;letter-spacing:.16em;margin:.35rem 0 0 1.1rem">DATA, DECODED.</div></div>', unsafe_allow_html=True)
    st.markdown("### Workspace")
    uploaded = st.file_uploader("Drop a CSV or Excel file", type=["csv", "xlsx", "xls"])
    if st.button("↗  Load sample dataset", use_container_width=True):
        st.session_state["load_sample"] = True
    st.markdown("---")
    st.caption("LOCAL-FIRST BY DESIGN")
    st.caption("Data preparation and analysis run in this Python process. Optional AI requests are restricted to a local Ollama endpoint.")
    st.markdown("---")
    st.caption("DATASENSE / ANALYTICS WORKSPACE")


hero_path = Path(__file__).parent / "datasense" / "immersive_hero.html"
components.html(hero_path.read_text(encoding="utf-8"), height=430, scrolling=False)

if uploaded is not None:
    try:
        raw_bytes = uploaded.getvalue()
        signature = (uploaded.name, len(raw_bytes), hash(raw_bytes))
        if st.session_state.get("source_signature") != signature:
            original = normalize_columns(parse_dataset(raw_bytes, uploaded.name))
            st.session_state["source_signature"] = signature
            st.session_state["original_data"] = original
            st.session_state["working_data"] = original.copy()
            st.session_state["dataset_name"] = uploaded.name
            st.session_state["notes"] = ""
    except Exception as exc:
        st.error(f"Could not read the uploaded file: {exc}")
        st.stop()
elif st.session_state.get("load_sample"):
    sample_path = Path(__file__).with_name("sales.csv")
    if not sample_path.exists():
        st.error("sales.csv was not found in the repository root.")
        st.stop()
    original = normalize_columns(pd.read_csv(sample_path, parse_dates=["date"]))
    st.session_state["original_data"] = original
    st.session_state["working_data"] = original.copy()
    st.session_state["dataset_name"] = "sales.csv · sample"
    st.session_state["source_signature"] = ("sample", len(original))
    st.session_state["load_sample"] = False

st.markdown('<div class="brand-kicker" style="margin:1.2rem 0 1.6rem">YOUR WORKSPACE / DATA, IN CONTEXT</div>', unsafe_allow_html=True)

if "working_data" not in st.session_state:
    st.markdown('<div style="padding:2rem 0 1rem;border-top:1px solid rgba(194,208,174,.18)"><div class="section-label">A NEW STUDY BEGINS HERE</div><h2 style="font-size:2.4rem!important;margin:.7rem 0">Bring a dataset into view.</h2><p style="max-width:580px;color:#a8b5a5">Upload a CSV or Excel workbook from the left panel, or open the sample study to explore the workspace. Your source file stays untouched while you work.</p></div>', unsafe_allow_html=True)
    if st.button("OPEN THE SAMPLE STUDY  ↗"):
        st.session_state["load_sample"] = True
        st.rerun()
    st.markdown('<div class="footer">01 / OBSERVE &nbsp;&nbsp; 02 / INTERPRET &nbsp;&nbsp; 03 / REFINE &nbsp;&nbsp; 04 / SHARE</div>', unsafe_allow_html=True)
    st.stop()

if st.session_state["working_data"].empty or st.session_state["working_data"].shape[1] == 0:
    st.warning("The selected dataset has no rows or columns.")
    st.stop()

data = st.session_state["working_data"]
profile = column_profile(data)
summary = quality_summary(data)
numeric = data.select_dtypes(include=np.number).columns.tolist()
categorical = data.select_dtypes(include=["object", "category", "bool", "string"]).columns.tolist()
correlations = top_correlations(data)
anomalies = outlier_report(data)

st.markdown(f'<div style="display:flex;align-items:center;gap:8px;color:#718084;font-size:.82rem;margin:.2rem 0 1rem"><span style="color:#9eafa0">●</span> ACTIVE DATASET <b style="color:#172c35">{st.session_state.get("dataset_name", "dataset")}</b><span style="margin-left:auto;font:.67rem DM Mono,monospace">WORKING COPY</span></div>', unsafe_allow_html=True)
m1, m2, m3, m4 = st.columns(4)
with m1: metric("Records", f"{summary['rows']:,}", "Current working rows")
with m2: metric("Fields", f"{summary['columns']:,}", f"{len(numeric)} numeric · {len(categorical)} categorical")
with m3: metric("Missing cells", f"{summary['missing_cells']:,}", f"{summary['missing_percent']}% of all cells")
with m4: metric("Duplicate rows", f"{summary['duplicate_rows']:,}", "Exact full-row matches")

overview, prepare, investigate, explore, analyst, export = st.tabs(["✳ Overview", "⌁ Prepare data", "◈ Investigate", "▦ Explore", "✧ AI analyst", "↓ Reports"])

with overview:
    st.markdown('<div class="section-label">01 / Automatic findings</div>', unsafe_allow_html=True)
    left, right = st.columns([1.1, .9], gap="large")
    with left:
        st.markdown("### What stands out")
        for insight in automatic_insights(data):
            st.markdown(f"- {insight}")
    with right:
        st.markdown("### Column composition")
        kinds = pd.DataFrame({"Type": ["Numeric", "Categorical", "Other"], "Columns": [len(numeric), len(categorical), max(len(data.columns)-len(numeric)-len(categorical), 0)]})
        fig = px.pie(kinds, names="Type", values="Columns", hole=.68)
        fig.update_traces(textposition="outside", textinfo="label+value", marker={"colors": ["#2B5364", "#B34A4A", "#9eafa0"]})
        st.plotly_chart(chart_theme(fig), use_container_width=True)
    st.markdown('<div class="section-label">02 / Column profile</div>', unsafe_allow_html=True)
    st.dataframe(profile, use_container_width=True, hide_index=True)
    st.markdown('<div class="section-label">03 / Descriptive statistics</div>', unsafe_allow_html=True)
    if numeric: st.dataframe(data[numeric].describe().T, use_container_width=True)
    else: st.info("No numeric columns were detected.")

with prepare:
    st.markdown('<div class="section-label">01 / Data quality workflow</div>', unsafe_allow_html=True)
    st.markdown("### Clean a working copy")
    st.caption("Your uploaded source remains unchanged. Cleaning is applied only when you choose to apply it.")
    with st.form("clean_form"):
        missing_strategy = st.selectbox("Missing-value treatment", ["Keep as-is", "Fill numeric with median", "Fill numeric with mean", "Fill all missing with value", "Drop rows with missing values"])
        fill_value = st.text_input("Replacement value (used only for fill-all)", value="Unknown")
        drop_dupes = st.checkbox("Remove exact duplicate rows")
        drop_empty = st.checkbox("Remove completely empty columns")
        preview_clean = st.checkbox("Show a preview of the cleaned result", value=True)
        clean_submit = st.form_submit_button("Apply cleaning to working copy")
    if clean_submit:
        cleaned, changes = clean_frame(data, missing_strategy, fill_value, drop_dupes, drop_empty)
        st.session_state["working_data"] = cleaned
        st.success(f"Cleaning applied · {changes['rows_removed']} rows removed · {changes['columns_removed']} columns removed · {changes['cells_remaining_missing']} missing cells remain.")
        st.rerun()
    if preview_clean:
        preview, _ = clean_frame(data, missing_strategy, fill_value, drop_dupes, drop_empty)
        st.caption(f"Preview: {len(preview):,} rows × {len(preview.columns):,} columns")
        st.dataframe(preview.head(100), use_container_width=True, hide_index=True)
    st.divider()
    st.markdown("### Feature engineering")
    st.caption("Create a new numeric feature without overwriting your source columns.")
    if numeric:
        with st.form("feature_form"):
            feature_name = st.text_input("New feature name", placeholder="e.g. profit_margin")
            operation = st.selectbox("Operation", ["Add", "Subtract", "Multiply", "Divide", "Percent change (A vs B)", "Log1p"])
            first = st.selectbox("First numeric field", numeric)
            second = st.selectbox("Second numeric field", numeric, index=min(1, len(numeric)-1), disabled=operation == "Log1p")
            feature_submit = st.form_submit_button("Create feature")
        if feature_submit:
            try:
                updated = add_derived_column(data, feature_name, operation, first, None if operation == "Log1p" else second)
                st.session_state["working_data"] = updated
                st.success(f"Created '{feature_name}'.")
                st.rerun()
            except ValueError as exc: st.error(str(exc))
    else: st.info("Feature engineering is available when the dataset contains numeric columns.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("↶ Reset to uploaded original", use_container_width=True):
            st.session_state["working_data"] = st.session_state["original_data"].copy()
            st.rerun()
    with c2: st.caption("Reset discards all cleaning and derived columns from this session's working copy.")

with investigate:
    st.markdown('<div class="section-label">01 / Relationships</div>', unsafe_allow_html=True)
    st.markdown("### Strongest numeric correlations")
    if not correlations.empty:
        st.dataframe(correlations.style.format({"Correlation": "{:.3f}"}), use_container_width=True, hide_index=True)
        fig = px.imshow(data[numeric].corr(min_periods=3), text_auto=".2f", aspect="auto", title="Correlation matrix", color_continuous_scale=["#B34A4A", "#F4F5F1", "#2B5364"], zmin=-1, zmax=1)
        st.plotly_chart(chart_theme(fig), use_container_width=True)
        st.caption("Correlation measures association, not causation. Outliers and confounding variables can distort relationships.")
    else: st.info("At least two numeric columns with sufficient observations are needed for correlations.")
    st.divider()
    st.markdown("### Anomaly screening")
    method = st.radio("Detection method", ["IQR", "Z-score"], horizontal=True)
    z_cutoff = st.slider("Absolute z-score threshold", 2.0, 5.0, 3.0, .25, disabled=method != "Z-score")
    anomaly_result = outlier_report(data, method, z_cutoff)
    if not anomaly_result.empty:
        st.dataframe(anomaly_result, use_container_width=True, hide_index=True)
        st.caption("Screening flags are for review, not automatic deletion recommendations.")
    else: st.info("Not enough numeric observations to screen for anomalies.")

with explore:
    st.markdown('<div class="section-label">01 / Chart studio</div>', unsafe_allow_html=True)
    st.markdown("### Build a focused view")
    chart_kind = st.selectbox("Visualization", ["Histogram", "Box plot", "Category ranking", "Scatter plot", "Time trend", "Correlation heatmap"])
    if chart_kind in ["Histogram", "Box plot"]:
        if numeric:
            field = st.selectbox("Numeric field", numeric, key="dist_field")
            if chart_kind == "Histogram":
                bins = st.slider("Bins", 5, 80, 30)
                fig = px.histogram(data, x=field, nbins=bins, title=f"Distribution of {field}")
            else: fig = px.box(data, y=field, points="outliers", title=f"Spread of {field}")
            st.plotly_chart(chart_theme(fig), use_container_width=True)
        else: st.info("This chart needs a numeric column.")
    elif chart_kind == "Category ranking":
        if categorical:
            field = st.selectbox("Category field", categorical)
            limit = st.slider("Categories to show", 5, 30, 15)
            counts = data[field].fillna("(Missing)").astype(str).value_counts().head(limit).rename_axis(field).reset_index(name="Records")
            fig = px.bar(counts.sort_values("Records"), x="Records", y=field, orientation="h", title=f"Most common values in {field}")
            fig.update_traces(marker_color="#B34A4A")
            st.plotly_chart(chart_theme(fig), use_container_width=True)
        else: st.info("No categorical columns were detected.")
    elif chart_kind == "Scatter plot":
        if len(numeric) >= 2:
            x = st.selectbox("Horizontal axis", numeric, key="scatter_x")
            y = st.selectbox("Vertical axis", numeric, index=1, key="scatter_y")
            color_by = st.selectbox("Color by", ["None"] + categorical)
            fig = px.scatter(data, x=x, y=y, color=None if color_by == "None" else color_by, opacity=.78, title=f"{y} vs {x}")
            st.plotly_chart(chart_theme(fig), use_container_width=True)
        else: st.info("Scatter plots need at least two numeric columns.")
    elif chart_kind == "Time trend":
        date_candidates = [col for col in data.columns if pd.api.types.is_datetime64_any_dtype(data[col])]
        date_candidates += [col for col in data.columns if col not in date_candidates and ("date" in col.lower() or "time" in col.lower())]
        if date_candidates and numeric:
            date_col = st.selectbox("Date field", date_candidates)
            value_col = st.selectbox("Measure", numeric)
            trend = data[[date_col, value_col]].copy()
            trend[date_col] = pd.to_datetime(trend[date_col], errors="coerce")
            trend[value_col] = pd.to_numeric(trend[value_col], errors="coerce")
            trend = trend.dropna().sort_values(date_col).groupby(pd.Grouper(key=date_col, freq="D"))[value_col].sum().reset_index()
            fig = px.line(trend, x=date_col, y=value_col, markers=True, title=f"{value_col} over time")
            st.plotly_chart(chart_theme(fig), use_container_width=True)
        else: st.info("A time trend needs a date/time-like column and a numeric measure.")
    else:
        if len(numeric) >= 2:
            fig = px.imshow(data[numeric].corr(min_periods=3), text_auto=".2f", aspect="auto", color_continuous_scale=["#B34A4A", "#F4F5F1", "#2B5364"], zmin=-1, zmax=1)
            st.plotly_chart(chart_theme(fig), use_container_width=True)
        else: st.info("A correlation heatmap needs at least two numeric columns.")
    st.divider()
    st.markdown("### Record filters")
    filter_col = st.selectbox("Filter column", list(data.columns))
    filter_numeric = filter_col in numeric
    filter_mode = st.selectbox("Filter rule", ["Contains", "Equals"] + (["Greater than", "Less than", "Between"] if filter_numeric else []))
    filter_text = st.text_input("Text value", key="filter_text") if filter_mode in ["Contains", "Equals"] else ""
    filter_low, filter_high = None, None
    if filter_mode in ["Greater than", "Less than"]: filter_low = st.number_input("Threshold", value=0.0)
    elif filter_mode == "Between":
        f1, f2 = st.columns(2)
        filter_low = f1.number_input("Minimum", value=0.0)
        filter_high = f2.number_input("Maximum", value=100.0)
    filtered = apply_filter(data, filter_col, filter_mode, filter_text, filter_low, filter_high)
    st.caption(f"{len(filtered):,} matching records out of {len(data):,}")
    st.dataframe(filtered.head(2000), use_container_width=True, hide_index=True)
    st.download_button("↓ Export filtered rows (CSV)", sanitize_frame_for_export(filtered).to_csv(index=False).encode("utf-8"), "datasense_filtered.csv", "text/csv")

with analyst:
    st.markdown('<div class="section-label">01 / Local intelligence</div>', unsafe_allow_html=True)
    st.markdown("### Ask questions about this dataset")
    st.caption("Uses a local Ollama server at localhost only. No cloud AI provider is called. The prompt includes column metadata, numeric summaries and a sample of up to 8 rows.")
    base_url = st.text_input("Ollama address", value="http://localhost:11434", help="For privacy, only localhost addresses are accepted.")
    if st.button("Check local models"):
        try:
            st.session_state["ollama_models"] = list_models(base_url)
            if not st.session_state["ollama_models"]:
                st.warning("Ollama is reachable, but no models are installed. Install one with ollama pull qwen2.5:3b.")
        except OllamaError as exc: st.error(str(exc))
    models = st.session_state.get("ollama_models", [])
    if models:
        model = st.selectbox("Model", models)
        st.warning("Submitting a question sends a sample of up to 8 dataset rows to your local Ollama process. Do not use this feature on a shared computer you do not control.")
        question = st.text_area("Your question", placeholder="Which fields appear most related to revenue? What should I investigate next?", height=100)
        if st.button("✧ Ask DataSense", disabled=not question.strip()):
            with st.spinner("Analysing locally…"):
                try:
                    answer = ask_dataset(data, question, model, base_url)
                    st.session_state["last_ai_answer"] = answer
                    st.session_state.setdefault("ai_history", []).append({"question": question, "answer": answer})
                except OllamaError as exc: st.error(str(exc))
        if st.session_state.get("last_ai_answer"):
            st.markdown("#### Analyst response")
            st.markdown(st.session_state["last_ai_answer"])
        history = st.session_state.get("ai_history", [])
        if len(history) > 1:
            with st.expander(f"Previous questions ({len(history)-1})"):
                for item in reversed(history[:-1]):
                    st.markdown(f"**Q: {item['question']}**")
                    st.markdown(item["answer"])
                    st.divider()
    else:
        st.info("Install Ollama locally, start its service, and select Check local models.")
        st.code("ollama serve\nollama pull qwen2.5:3b", language="bash")

with export:
    st.markdown('<div class="section-label">01 / Work products</div>', unsafe_allow_html=True)
    st.markdown("### Keep your analysis")
    notes = st.text_area("Analysis notes", key="notes", placeholder="Record decisions, assumptions, follow-up questions and findings…", height=140)
    report = ["# DataSense analysis report", "", f"- Dataset: {st.session_state.get('dataset_name', 'dataset')}", f"- Generated: {datetime.now().astimezone().isoformat(timespec='minutes')}", f"- Working shape: {len(data):,} rows × {len(data.columns):,} columns", f"- Missing cells: {summary['missing_cells']:,} ({summary['missing_percent']}%)", f"- Duplicate rows: {summary['duplicate_rows']:,}", "", "## Automatic findings"]
    report.extend(f"- {item}" for item in automatic_insights(data))
    report.extend(["", "## Correlations", correlations.to_markdown(index=False) if not correlations.empty else "Not enough numeric columns.", "", "## Anomaly screening", anomalies.to_markdown(index=False) if not anomalies.empty else "No anomaly report available.", "", "## Notes", notes or "No notes added."])
    st.download_button("↓ Download analysis report (Markdown)", "\n".join(report), "datasense_analysis.md", "text/markdown")
    try:
        workbook = make_excel_report(data, profile, correlations, anomalies, notes)
        st.download_button("↓ Download full Excel workbook", workbook, "datasense_workbook.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as exc: st.error(f"Could not create Excel workbook: {exc}")
    st.download_button("↓ Download current working data (CSV)", sanitize_frame_for_export(data).to_csv(index=False).encode("utf-8"), "datasense_cleaned_data.csv", "text/csv")

st.markdown('<div class="footer">DATASENSE · LOCAL-FIRST ANALYTICS WORKSPACE · BUILT FOR DEEPER WORK</div>', unsafe_allow_html=True)
