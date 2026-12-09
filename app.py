from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="DataSense — Data, decoded",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# A restrained glassmorphism system: warm neutrals, deep teal, coral accents.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root{--ink:#172c35;--teal:#2B5364;--coral:#B34A4A;--sand:#E8D7B5;--sage:#9eafa0;--muted:#718084;--glass:rgba(255,255,255,.68)}
html,body,[class*="css"]{font-family:'Space Grotesk',sans-serif;color:var(--ink)}
.stApp{background:radial-gradient(ellipse at 8% 0%,rgba(232,215,181,.35),transparent 34%),radial-gradient(ellipse at 92% 12%,rgba(158,175,160,.22),transparent 30%),linear-gradient(180deg,#f7f7f3,#eef2ef)}
.block-container{max-width:1480px;padding-top:2rem;padding-bottom:4rem}
[data-testid="stHeader"]{background:rgba(247,247,243,.72)}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#2B5364,#1d3944);border-right:1px solid rgba(255,255,255,.12)}
section[data-testid="stSidebar"] *{color:#f5f4ee}
section[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.18)}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:rgba(255,255,255,.1);border:1px dashed rgba(255,255,255,.35);border-radius:16px}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{color:var(--ink)}
h1,h2,h3,h4{letter-spacing:-.045em;color:var(--ink)}
code,[data-testid="stMetricValue"],.mono{font-family:'DM Mono',monospace!important}
.brand-kicker,.section-label{font:500 .7rem 'DM Mono',monospace;letter-spacing:.16em;text-transform:uppercase;color:var(--coral)}
.hero{position:relative;overflow:hidden;padding:2.2rem 2.3rem;margin:.4rem 0 1.4rem;border:1px solid rgba(255,255,255,.9);border-radius:26px;background:linear-gradient(118deg,rgba(255,255,255,.84),rgba(255,255,255,.42));box-shadow:0 18px 48px rgba(31,55,62,.08);backdrop-filter:blur(18px)}
.hero:after{content:"";position:absolute;width:220px;height:220px;right:5%;top:-75px;opacity:.5;background:linear-gradient(90deg,transparent 48%,rgba(43,83,100,.12) 48% 52%,transparent 52%),linear-gradient(0deg,transparent 48%,rgba(43,83,100,.12) 48% 52%,transparent 52%);background-size:22px 22px;mask-image:linear-gradient(135deg,#000,transparent 75%);pointer-events:none}
.hero-title{font-size:clamp(2.1rem,4vw,3.6rem);line-height:1.02;font-weight:700;letter-spacing:-.07em;margin:.25rem 0 .7rem}
.hero-copy{color:var(--muted);max-width:650px;font-size:1rem;line-height:1.65}
.pixel{display:inline-block;width:11px;height:11px;background:var(--coral);box-shadow:11px 0 0 var(--sand),0 11px 0 var(--teal),11px 11px 0 var(--sage);transform:scale(.8);margin-right:12px;vertical-align:middle}
.glass-card{background:var(--glass);border:1px solid rgba(255,255,255,.92);border-radius:20px;padding:1.2rem 1.25rem;box-shadow:0 12px 34px rgba(31,55,62,.055);backdrop-filter:blur(16px)}
.metric-label{font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.metric-value{font:600 1.75rem 'DM Mono',monospace;color:var(--teal);margin-top:.35rem}
.metric-note{font-size:.75rem;color:var(--muted);margin-top:.2rem}
div[data-testid="stTabs"] button[role="tab"]{border-radius:999px;padding:.55rem .95rem;margin-right:.25rem;transition:all .2s ease;border:1px solid transparent}
div[data-testid="stTabs"] button[aria-selected="true"]{background:rgba(43,83,100,.1);border-color:rgba(43,83,100,.18);color:var(--teal);font-weight:700}
div[data-testid="stTabs"] button:hover{background:rgba(232,215,181,.36)}
.stButton>button,.stDownloadButton>button{border:1px solid rgba(43,83,100,.22);border-radius:13px;background:linear-gradient(135deg,#2B5364,#376b78);color:white;font-weight:600;padding:.62rem 1rem;box-shadow:0 5px 0 rgba(23,44,53,.16),0 10px 22px rgba(43,83,100,.14);transition:transform .18s cubic-bezier(.2,.8,.2,1),box-shadow .18s ease,filter .18s ease}
.stButton>button:hover,.stDownloadButton>button:hover{color:white;filter:brightness(1.08);transform:translateY(-3px);box-shadow:0 8px 0 rgba(23,44,53,.12),0 16px 28px rgba(43,83,100,.2);border-color:rgba(43,83,100,.35)}
.stButton>button:active,.stDownloadButton>button:active{transform:translateY(2px);box-shadow:0 2px 0 rgba(23,44,53,.18)}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible{outline:3px solid rgba(179,74,74,.42);outline-offset:3px}
[data-testid="stMetric"]{background:var(--glass);border:1px solid rgba(255,255,255,.95);border-radius:18px;padding:1rem;box-shadow:0 10px 28px rgba(31,55,62,.045);backdrop-filter:blur(14px)}
[data-testid="stDataFrame"],[data-testid="stPlotlyChart"]{border:1px solid rgba(255,255,255,.9);border-radius:17px;overflow:hidden;box-shadow:0 10px 28px rgba(31,55,62,.045)}
[data-testid="stTextInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div{border-radius:12px}
.empty-state{border:1px dashed rgba(43,83,100,.28);border-radius:22px;padding:2rem;background:rgba(255,255,255,.48);text-align:center}
.footer{color:#829092;font: .7rem 'DM Mono',monospace;letter-spacing:.08em;border-top:1px solid rgba(43,83,100,.13);padding-top:1rem;margin-top:2.5rem}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False, max_entries=8)
def parse_dataset(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Cache parsing by file content so Streamlit reruns don't re-read the file."""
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
    raise ValueError("Unsupported format. Upload a CSV or Excel workbook.")


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    names, seen = [], {}
    for index, raw in enumerate(frame.columns, start=1):
        name = str(raw).strip() or f"column_{index}"
        count = seen.get(name, 0)
        seen[name] = count + 1
        names.append(name if count == 0 else f"{name}_{count + 1}")
    frame.columns = names
    return frame


def numeric_columns(frame: pd.DataFrame) -> list[str]:
    return frame.select_dtypes(include=np.number).columns.tolist()


def categorical_columns(frame: pd.DataFrame) -> list[str]:
    return frame.select_dtypes(include=["object", "category", "bool", "string"]).columns.tolist()


@st.cache_data(show_spinner=False, max_entries=12)
def quality_profile(frame: pd.DataFrame) -> pd.DataFrame:
    missing = frame.isna().sum()
    denominator = max(len(frame), 1)
    return pd.DataFrame({
        "Column": frame.columns,
        "Data type": [str(dtype) for dtype in frame.dtypes],
        "Missing values": [int(missing[col]) for col in frame.columns],
        "Missing (%)": [round(float(missing[col]) / denominator * 100, 2) for col in frame.columns],
        "Unique values": [int(frame[col].nunique(dropna=True)) for col in frame.columns],
    })


def insights(frame: pd.DataFrame) -> list[str]:
    rows, cols = frame.shape
    missing = int(frame.isna().to_numpy().sum())
    duplicates = int(frame.duplicated().sum())
    notes = [
        f"Your dataset contains **{rows:,} rows** across **{cols:,} columns**.",
        f"There are **{missing:,} missing cells** and **{duplicates:,} fully duplicated rows**.",
    ]
    nums, cats = numeric_columns(frame), categorical_columns(frame)
    if nums:
        col = nums[0]
        values = frame[col].dropna()
        if not values.empty:
            notes.append(f"**{col}** has a mean of **{values.mean():,.2f}** and a median of **{values.median():,.2f}**.")
            notes.append(f"Values range from **{values.min():,.2f}** to **{values.max():,.2f}** in **{col}**.")
    if cats:
        col = cats[0]
        mode = frame[col].dropna().mode()
        if not mode.empty:
            value = str(mode.iloc[0])
            count = int((frame[col] == mode.iloc[0]).sum())
            notes.append(f"The most frequent value in **{col}** is **{value[:80]}** ({count:,} rows).")
    if not nums and not cats:
        notes.append("No standard numeric or categorical columns were found to summarize.")
    return notes


def themed_chart(fig):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        font={"family": "Space Grotesk, sans-serif", "color": "#2B5364"},
        margin={"l": 18, "r": 18, "t": 58, "b": 18},
        colorway=["#2B5364", "#B34A4A", "#9eafa0", "#d2ad72", "#6f8790"],
        hoverlabel={"bgcolor": "#172c35", "font": {"color": "#ffffff"}},
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="rgba(43,83,100,.09)", zeroline=False)
    return fig


def metric(label: str, value: str, note: str) -> None:
    st.markdown(
        f'<div class="glass-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
        unsafe_allow_html=True,
    )


# Sidebar
with st.sidebar:
    st.markdown(
        '<div style="padding:.5rem 0 1.2rem"><span class="pixel"></span>'
        '<span style="font-size:1.3rem;font-weight:700;letter-spacing:-.06em">DataSense</span>'
        '<div style="font: .65rem DM Mono,monospace;opacity:.68;letter-spacing:.16em;margin:.35rem 0 0 1.2rem">DATA, DECODED.</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Workspace")
    uploaded = st.file_uploader("Drop a dataset", type=["csv", "xlsx", "xls"])
    if st.button("↗  Load sample dataset", use_container_width=True):
        st.session_state["use_sample"] = True
    st.markdown("---")
    st.markdown("**Your data stays yours.**")
    st.caption("Files are processed in this Streamlit session. This code does not intentionally save uploads to the repository or send them to an external AI provider. Hosting policies may differ.")
    st.markdown("---")
    st.caption("DATASENSE / MVP 01")


# Resolve active dataset. The sample CSV is at repository root.
error_message = None
if uploaded is not None:
    try:
        active = normalize_columns(parse_dataset(uploaded.getvalue(), uploaded.name))
        st.session_state["active_data"] = active
        st.session_state["active_data_name"] = uploaded.name
        st.session_state["use_sample"] = False
    except Exception as exc:
        active = None
        error_message = str(exc)
elif st.session_state.get("use_sample"):
    sample_path = Path(__file__).with_name("sales.csv")
    if sample_path.exists():
        active = normalize_columns(pd.read_csv(sample_path, parse_dates=["date"]))
        st.session_state["active_data"] = active
        st.session_state["active_data_name"] = "sales.csv · sample"
    else:
        active = None
        error_message = "sales.csv was not found beside app.py."
elif "active_data" in st.session_state:
    active = st.session_state["active_data"]
else:
    active = None


# Main header
st.markdown(
    '<div class="brand-kicker">A clearer view of your data</div>'
    '<div style="display:flex;align-items:center;gap:8px"><span class="pixel"></span>'
    '<h1 style="margin:0;font-size:2.55rem">DataSense</h1></div>'
    '<p style="color:#718084;margin:.35rem 0 1.2rem">Explore the signal. Understand the story. Make better decisions.</p>',
    unsafe_allow_html=True,
)

if error_message:
    st.error(f"Could not load this dataset: {error_message}")

if active is None:
    st.markdown(
        '<div class="hero"><div class="brand-kicker">Your analysis workspace</div>'
        '<div class="hero-title">Make data<br>make sense.</div>'
        '<div class="hero-copy">Bring a CSV or Excel file into your workspace. DataSense maps its structure, '
        'surfaces data-quality issues and helps you explore patterns through interactive visuals.</div>'
        '<div style="margin-top:1.6rem;font: .7rem DM Mono,monospace;color:#2B5364;letter-spacing:.12em">'
        '01 / PROFILE &nbsp;&nbsp; 02 / INVESTIGATE &nbsp;&nbsp; 03 / EXPORT</div></div>',
        unsafe_allow_html=True,
    )
    a, b, c = st.columns(3)
    with a:
        st.markdown('<div class="glass-card"><div class="section-label">01 / Understand</div><h3>Know your data</h3><p style="color:#718084">Dataset profiles, column types, summary statistics and distributions.</p></div>', unsafe_allow_html=True)
    with b:
        st.markdown('<div class="glass-card"><div class="section-label">02 / Validate</div><h3>Find the gaps</h3><p style="color:#718084">Spot missing values, duplicate records and potential numeric outliers.</p></div>', unsafe_allow_html=True)
    with c:
        st.markdown('<div class="glass-card"><div class="section-label">03 / Explore</div><h3>See the signal</h3><p style="color:#718084">Build interactive charts, search records and export a portable report.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="empty-state"><span class="pixel"></span><h3>Ready when you are.</h3><p style="color:#718084">Upload a file from the left panel or load the sample sales dataset.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="footer">DATASENSE · STATISTICAL ANALYSIS WORKSPACE · AI EXPLANATIONS NOT YET CONNECTED</div>', unsafe_allow_html=True)
    st.stop()

if active.empty or len(active.columns) == 0:
    st.warning("This dataset has no records or columns to analyse.")
    st.stop()

rows, col_count = active.shape
nums, cats = numeric_columns(active), categorical_columns(active)
missing_count = int(active.isna().to_numpy().sum())
duplicate_count = int(active.duplicated().sum())
profile = quality_profile(active)
dataset_name = st.session_state.get("active_data_name", "dataset")

st.markdown(
    f'<div style="display:flex;align-items:center;gap:8px;color:#718084;font-size:.82rem;margin:.2rem 0 1rem">'
    f'<span style="color:#9eafa0">●</span> ACTIVE DATASET <b style="color:#172c35">{dataset_name}</b>'
    f'<span style="margin-left:auto;font: .67rem DM Mono,monospace">LIVE SESSION</span></div>',
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4)
with m1:
    metric("Total records", f"{rows:,}", "Rows in this dataset")
with m2:
    metric("Data fields", f"{col_count:,}", f"{len(nums)} numeric · {len(cats)} categorical")
with m3:
    metric("Missing cells", f"{missing_count:,}", f"{missing_count / max(rows * col_count, 1) * 100:.1f}% of all cells")
with m4:
    metric("Duplicate rows", f"{duplicate_count:,}", "Exact full-row matches")

overview, quality, visuals, explorer = st.tabs(["✳  Overview", "⌁  Data quality", "▦  Visual explorer", "▤  Data table"])

with overview:
    st.markdown('<div class="section-label">01 / Executive snapshot</div>', unsafe_allow_html=True)
    left, right = st.columns([1.1, .9], gap="large")
    with left:
        st.markdown("### What stands out")
        for note in insights(active):
            st.markdown(f"- {note}")
    with right:
        st.markdown("### Dataset composition")
        composition = pd.DataFrame({"Type": ["Numeric", "Categorical", "Other"], "Columns": [len(nums), len(cats), max(col_count - len(nums) - len(cats), 0)]})
        fig = px.pie(composition, names="Type", values="Columns", hole=.68)
        fig.update_traces(textposition="outside", textinfo="label+value", marker={"colors": ["#2B5364", "#B34A4A", "#9eafa0"]})
        st.plotly_chart(themed_chart(fig), use_container_width=True)
    st.markdown('<div class="section-label">02 / Statistical profile</div>', unsafe_allow_html=True)
    if nums:
        st.dataframe(active[nums].describe().T, use_container_width=True)
    else:
        st.info("No numeric columns were detected.")
    st.markdown('<div class="section-label">03 / Column map</div>', unsafe_allow_html=True)
    st.dataframe(profile, use_container_width=True, hide_index=True)

with quality:
    st.markdown('<div class="section-label">01 / Integrity report</div>', unsafe_allow_html=True)
    st.markdown("### Where does the data need attention?")
    st.dataframe(profile, use_container_width=True, hide_index=True)
    q1, q2, q3 = st.columns(3)
    q1.metric("Missing cells", f"{missing_count:,}")
    q2.metric("Duplicate records", f"{duplicate_count:,}")
    q3.metric("Columns with gaps", f"{int((profile['Missing values'] > 0).sum()):,}")
    st.markdown('<div class="section-label">02 / Potential outliers · IQR</div>', unsafe_allow_html=True)
    records = []
    for col in nums:
        values = active[col].dropna()
        if len(values) < 4:
            continue
        lower_q, upper_q = values.quantile([.25, .75])
        spread = upper_q - lower_q
        low, high = lower_q - 1.5 * spread, upper_q + 1.5 * spread
        records.append({"Column": col, "Lower fence": low, "Upper fence": high, "Potential outliers": int(((values < low) | (values > high)).sum())})
    if records:
        st.dataframe(pd.DataFrame(records).round(3), use_container_width=True, hide_index=True)
        st.caption("IQR flags are screening indicators, not proof that a value is erroneous.")
    else:
        st.info("There are not enough numeric observations for IQR screening.")

with visuals:
    st.markdown('<div class="section-label">01 / Chart studio</div>', unsafe_allow_html=True)
    st.markdown("### Turn columns into a visual story")
    chart_type = st.selectbox("Choose a visualization", ["Histogram", "Category ranking", "Scatter plot", "Correlation heatmap"])
    if chart_type == "Histogram":
        if nums:
            field = st.selectbox("Numeric field", nums)
            bins = st.slider("Number of bins", 5, 80, 30)
            fig = px.histogram(active, x=field, nbins=bins, title=f"Distribution of {field}")
            fig.update_traces(marker_color="#2B5364", marker_line_color="#ffffff", marker_line_width=1)
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        else:
            st.info("A histogram needs at least one numeric column.")
    elif chart_type == "Category ranking":
        if cats:
            field = st.selectbox("Category field", cats)
            limit = st.slider("Categories to display", 5, 30, 15)
            counts = active[field].fillna("(Missing)").astype(str).value_counts().head(limit).rename_axis(field).reset_index(name="Records")
            fig = px.bar(counts.sort_values("Records"), x="Records", y=field, orientation="h", title=f"Most common values in {field}")
            fig.update_traces(marker_color="#B34A4A")
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        else:
            st.info("A category ranking needs at least one categorical column.")
    elif chart_type == "Scatter plot":
        if len(nums) >= 2:
            x_col, y_col, color_col = st.columns(3)
            x = x_col.selectbox("Horizontal axis", nums, index=0)
            y = y_col.selectbox("Vertical axis", nums, index=1)
            color = color_col.selectbox("Color by", ["None"] + cats)
            fig = px.scatter(active, x=x, y=y, color=None if color == "None" else color, title=f"{y} vs {x}", opacity=.78)
            fig.update_traces(marker={"size": 9, "line": {"width": 1, "color": "#ffffff"}})
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        else:
            st.info("A scatter plot needs at least two numeric columns.")
    else:
        if len(nums) >= 2:
            corr = active[nums].corr(numeric_only=True)
            fig = px.imshow(corr, text_auto=".2f", aspect="auto", title="Numeric correlation matrix", color_continuous_scale=["#B34A4A", "#F4F5F1", "#2B5364"], zmin=-1, zmax=1)
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        else:
            st.info("A correlation heatmap needs at least two numeric columns.")

with explorer:
    st.markdown('<div class="section-label">01 / Record explorer</div>', unsafe_allow_html=True)
    st.markdown("### Search and inspect records")
    query = st.text_input("Search every column", placeholder="Type a value, product, region…")
    filtered = active
    if query:
        # Literal matching avoids regex errors and operates column-wise.
        searchable = active.astype("string").fillna("")
        mask = searchable.apply(lambda col: col.str.contains(query, case=False, regex=False, na=False)).any(axis=1)
        filtered = active.loc[mask]
    st.caption(f"Showing {len(filtered):,} of {rows:,} records · preview capped at 1,000 rows")
    st.dataframe(filtered.head(1000), use_container_width=True, hide_index=True)
    st.download_button("↓  Export filtered CSV", filtered.to_csv(index=False).encode("utf-8"), "datasense_filtered.csv", "text/csv")

st.markdown("---")
st.markdown('<div class="section-label">04 / Take your findings with you</div>', unsafe_allow_html=True)
st.markdown("### Export analysis")
report_lines = [
    "# DataSense analysis report",
    f"**Dataset:** {dataset_name}",
    f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    f"**Shape:** {rows:,} rows × {col_count:,} columns",
    "",
    "## Key insights",
]
report_lines.extend(f"- {note.replace('**', '')}" for note in insights(active))
report_lines.extend(["", "## Data quality", profile.to_markdown(index=False)])
st.download_button("↓  Download Markdown report", "\n".join(report_lines), "datasense_report.md", "text/markdown")
st.markdown('<div class="footer">DATASENSE · BUILT FOR CURIOUS MINDS · TRANSPARENT STATISTICAL INSIGHTS</div>', unsafe_allow_html=True)
