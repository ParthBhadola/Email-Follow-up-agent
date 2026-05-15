import streamlit as st
import pandas as pd
import io
import os
import tempfile
from datetime import date

from data_loader import get_sample_data, load_records, determine_stage
from agent import generate_email
from email_sender import send_email, get_audit_log
import plotly.graph_objects as go

st.set_page_config(
    page_title="TCI – Credit Follow-Up",
    page_icon="🪔",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;500;600;700&family=Poppins:wght@300;400;500;600&display=swap');

html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }

[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarNav"] { display: none !important; }

.stApp {
    background-color: #0C0A05;
    background-image: radial-gradient(rgba(201,151,62,0.06) 1px, transparent 1px);
    background-size: 32px 32px;
    color: #F0EAD6;
}

.stApp > header {
    background: linear-gradient(90deg,#5A3E0A,#C9973E,#F0D060,#D4AF37,#C9973E,#5A3E0A) !important;
    height: 3px !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg,#9A6F0A,#D4AF37,#F0D060,#D4AF37,#9A6F0A) !important;
    color: #0C0A05 !important;
    border: none !important;
    border-radius: 3px !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    letter-spacing: 3px !important;
    text-transform: uppercase !important;
    box-shadow: 0 2px 14px rgba(212,175,55,0.22) !important;
    padding: 0.55rem 1rem !important;
    transition: box-shadow 0.2s, transform 0.2s !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 4px 22px rgba(212,175,55,0.42) !important;
    transform: translateY(-1px) !important;
}

.stButton > button:not([kind="primary"]) {
    background: rgba(255,255,255,0.02) !important;
    color: #8A7A5A !important;
    border: 1px solid #3A2C0A !important;
    border-radius: 3px !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 400 !important;
    font-size: 0.82rem !important;
    letter-spacing: 0.3px !important;
    transition: all 0.18s !important;
    padding: 0.5rem 0.8rem !important;
}
.stButton > button:not([kind="primary"]):hover {
    border-color: #C9973E !important;
    color: #D4AF37 !important;
    background: rgba(201,151,62,0.07) !important;
}

[data-testid="stToggle"] {
    background: rgba(212,175,55,0.04) !important;
    border: 1px solid #3A2C0A !important;
    border-radius: 6px !important;
    padding: 10px 13px !important;
}
[data-testid="stToggle"] p,
[data-testid="stToggle"] span {
    font-family: 'Poppins', sans-serif !important;
    font-size: 0.8rem !important;
    color: #A89878 !important;
}
[data-testid="stToggle"] input:checked ~ div { background-color: #D4AF37 !important; }
[data-testid="stToggle"] > label > div { background-color: #3A2C0A !important; }

[data-testid="stFileUploader"] {
    background: #141009 !important;
    border: 1px dashed #3A2C0A !important;
    border-radius: 6px !important;
}
[data-testid="stFileUploader"] * { color: #8A7A5A !important; }

[data-testid="stExpander"] {
    background: #161109 !important;
    border: 1px solid #2E220A !important;
    border-radius: 6px !important;
    margin-bottom: 6px !important;
}
[data-testid="stExpander"] summary {
    font-family: 'Poppins', sans-serif !important;
    font-size: 0.84rem !important;
    color: #C8B890 !important;
    padding: 10px 14px !important;
}
[data-testid="stExpander"] summary:hover { color: #D4AF37 !important; }

.stTextArea textarea, .stTextInput input {
    background: #0E0B06 !important;
    color: #C8B890 !important;
    border: 1px solid #2E220A !important;
    border-radius: 4px !important;
    font-family: 'Poppins', sans-serif !important;
    font-size: 0.83rem !important;
    line-height: 1.6 !important;
}

[data-testid="stCaptionContainer"] { color: #6A5A3A !important; }

[data-testid="stAlert"] {
    background: #141009 !important;
    border: 1px solid #2E220A !important;
    border-radius: 6px !important;
    color: #C8B890 !important;
}

hr { border-color: #2E220A !important; opacity: 0.5 !important; }
[data-testid="stDataFrame"] iframe { border-radius: 6px !important; }
[data-testid="stSpinner"] p { color: #D4AF37 !important; font-family: 'Poppins', sans-serif !important; }

[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(135deg, #161109 0%, #0F0C05 100%) !important;
    border-color: #2E220A !important;
    border-radius: 8px !important;
    padding: 10px 16px !important;
}

/* Progress bar gold */
[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg,#9A6F0A,#D4AF37,#F0D060) !important;
}

/* Plotly chart containers */
[data-testid="stPlotlyChart"] {
    background: linear-gradient(135deg,#161109,#0F0C05) !important;
    border: 1px solid #2E220A !important;
    border-radius: 8px !important;
    padding: 10px !important;
}

/* Download button */
[data-testid="stDownloadButton"] > button {
    background: rgba(212,175,55,0.06) !important;
    color: #C9973E !important;
    border: 1px solid #5A3E0A !important;
    border-radius: 3px !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.8rem !important;
    letter-spacing: 2px !important;
    text-transform: uppercase !important;
}
[data-testid="stDownloadButton"] > button:hover {
    border-color: #D4AF37 !important;
    color: #D4AF37 !important;
}

/* ─────────────── Custom classes ─────────────── */
.page-header {
    padding: 32px 0 20px 0;
    border-bottom: 1px solid #2E220A;
    margin-bottom: 28px;
}
.ph-eyebrow {
    font-family: 'Poppins', sans-serif;
    font-size: 0.6rem;
    color: #6A5A3A;
    letter-spacing: 5px;
    text-transform: uppercase;
    margin-bottom: 10px;
    text-align: center;
}
.ph-wordmark-row {
    display: flex;
    align-items: center;
    gap: 18px;
}
.ph-rule { flex:1; height:1px; background:linear-gradient(90deg,transparent,#5A3E0A); }
.ph-rule-r { flex:1; height:1px; background:linear-gradient(90deg,#5A3E0A,transparent); }
.ph-name {
    font-family: 'Rajdhani', sans-serif;
    font-size: 2.6rem;
    font-weight: 700;
    color: #D4AF37;
    letter-spacing: 5px;
    text-transform: uppercase;
    text-shadow: 0 0 48px rgba(212,175,55,0.22);
    white-space: nowrap;
    line-height: 1;
    margin-bottom: 2px;
}
.ph-sub {
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.82rem;
    font-weight: 500;
    color: #6A5A3A;
    letter-spacing: 5px;
    text-transform: uppercase;
    text-align: center;
    margin-top: 0;
}
.ph-ornament { color:#5A3E0A; font-size:1rem; letter-spacing:10px; margin:10px 0 0 0; text-align:center; }

.ctrl-group-label {
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.6rem;
    font-weight: 700;
    color: #5A4A2A;
    letter-spacing: 3.5px;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.mode-pill {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-top: 8px;
}
.mode-pill-dry { background:rgba(212,175,55,0.1); border:1px solid #5A4A1A; color:#C9973E; }
.mode-pill-live { background:rgba(183,28,28,0.12); border:1px solid #5D1A1A; color:#E05252; }

.section-head {
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.68rem;
    font-weight: 700;
    color: #6A5A3A;
    letter-spacing: 3.5px;
    text-transform: uppercase;
    padding-bottom: 10px;
    border-bottom: 1px solid #2E220A;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 10px;
}
.section-head::after { content:''; flex:1; height:1px; background:linear-gradient(90deg,#2E220A,transparent); }

.kpi-card {
    background: linear-gradient(160deg,#1C1508 0%,#110E05 100%);
    border: 1px solid #2E220A;
    border-top: 2px solid #D4AF37;
    border-radius: 5px;
    padding: 18px 14px 14px 14px;
    text-align: center;
}
.kpi-card.escalated-kpi { border-top-color:#922B21; }
.kpi-card.paid-kpi { border-top-color:#2D6A4F; }
.kpi-val {
    font-family: 'Rajdhani', sans-serif;
    font-size: 2.2rem;
    font-weight: 700;
    color: #D4AF37;
    line-height: 1;
    letter-spacing: 1px;
}
.kpi-label {
    font-family: 'Poppins', sans-serif;
    font-size: 0.58rem;
    color: #6A5A3A;
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-top: 5px;
}

.orn-sep { text-align:center; padding:18px 0; color:#2E220A; font-size:0.9rem; letter-spacing:12px; }

.stage-pill {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin: 3px 4px;
}

.stage-tag {
    display: inline-block;
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.62rem;
    font-weight: 700;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 2px;
    border: 1px solid currentColor;
    opacity: 0.85;
}

.paid-badge {
    display: inline-block;
    background: rgba(45,106,79,0.15);
    border: 1px solid #2D6A4F;
    color: #4CAF82;
    padding: 4px 14px;
    border-radius: 20px;
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.chart-title {
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.68rem;
    font-weight: 700;
    color: #6A5A3A;
    letter-spacing: 3px;
    text-transform: uppercase;
    margin-bottom: 8px;
}

.tci-footer {
    text-align: center;
    padding: 30px 0 18px 0;
    border-top: 1px solid #1E1608;
    margin-top: 40px;
    font-family: 'Poppins', sans-serif;
    font-size: 0.55rem;
    color: #2E220A;
    letter-spacing: 3px;
    text-transform: uppercase;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "data_mode" not in st.session_state:
    st.session_state.data_mode = "sample"
if "dry_run" not in st.session_state:
    st.session_state.dry_run = True
if "results" not in st.session_state:
    st.session_state.results = None
if "paid_invoices" not in st.session_state:
    st.session_state.paid_invoices = set()

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
    <div class="ph-eyebrow">✦ &nbsp; Established 1961 &nbsp; ✦ &nbsp; New Delhi, India</div>
    <div class="ph-wordmark-row">
        <div class="ph-rule"></div>
        <div style="text-align:center;">
            <div class="ph-name">Travel Corporation of India</div>
            <div class="ph-sub">Credit Follow-Up Intelligence System</div>
        </div>
        <div class="ph-rule-r"></div>
    </div>
    <div class="ph-ornament">— &nbsp; ❋ &nbsp; —</div>
</div>
""", unsafe_allow_html=True)

# ── Control Row ───────────────────────────────────────────────────────────────
with st.container(border=True):
    col_src, col_sep1, col_mode, col_sep2, col_run = st.columns(
        [4.5, 0.05, 3.5, 0.05, 2.5], vertical_alignment="center"
    )

    with col_src:
        st.markdown('<div class="ctrl-group-label">Invoice Data Source</div>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        with b1:
            t = "primary" if st.session_state.data_mode == "sample" else "secondary"
            if st.button("📊  Sample Dataset", key="btn_sample", use_container_width=True, type=t):
                st.session_state.data_mode = "sample"
                st.rerun()
        with b2:
            t = "primary" if st.session_state.data_mode == "upload" else "secondary"
            if st.button("📁  Upload File", key="btn_upload", use_container_width=True, type=t):
                st.session_state.data_mode = "upload"
                st.rerun()

    with col_mode:
        st.markdown('<div class="ctrl-group-label">Send Mode</div>', unsafe_allow_html=True)
        dry = st.toggle(
            "Dry Run — preview only" if st.session_state.dry_run else "Live — emails will be sent",
            value=st.session_state.dry_run,
            key="dry_toggle",
        )
        st.session_state.dry_run = dry
        if dry:
            st.markdown('<span class="mode-pill mode-pill-dry">✦ &nbsp; Preview Mode</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="mode-pill mode-pill-live">⚠ &nbsp; Live Send</span>', unsafe_allow_html=True)

    with col_run:
        run_btn = st.button("▶  Run Agent", use_container_width=True, type="primary", key="run_agent")

# ── File uploader ─────────────────────────────────────────────────────────────
uploaded_file = None
if st.session_state.data_mode == "upload":
    uploaded_file = st.file_uploader(
        "Drop your invoice CSV or Excel file here",
        type=["csv", "xlsx"],
        label_visibility="visible",
    )

st.markdown('<div style="height:1px;background:linear-gradient(90deg,transparent,#2E220A 30%,#2E220A 70%,transparent);margin:24px 0;"></div>', unsafe_allow_html=True)

# ── Stage config ──────────────────────────────────────────────────────────────
STAGE_COLORS = {1: "#2D6A4F", 2: "#B8960A", 3: "#C67C28", 4: "#B71C1C", 5: "#7B1818"}
STAGE_BG     = {1: "rgba(45,106,79,0.15)", 2: "rgba(184,150,10,0.15)",
                3: "rgba(198,124,40,0.15)", 4: "rgba(183,28,28,0.15)", 5: "rgba(123,24,24,0.15)"}
STAGE_LABELS = {
    1: "Stage 1 — Warm",
    2: "Stage 2 — Polite",
    3: "Stage 3 — Formal",
    4: "Stage 4 — Stern",
    5: "Escalated",
}
GOLD_SHADES = ["#D4AF37","#C9973E","#B8860B","#8B6914","#A0522D","#CD853F","#DAA520","#F0E68C"]

# ── Run Agent ─────────────────────────────────────────────────────────────────
if run_btn:
    if st.session_state.data_mode == "upload" and not uploaded_file:
        st.error("Please upload an invoice file first.")
        st.stop()

    if st.session_state.data_mode == "sample":
        records = get_sample_data()
    else:
        suffix = ".csv" if uploaded_file.name.endswith(".csv") else ".xlsx"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name
        try:
            records = load_records(tmp_path)
        finally:
            os.unlink(tmp_path)

    results = []
    total_rec = len(records)
    bar = st.progress(0, text="Initialising agent…")
    status_slot = st.empty()

    for i, record in enumerate(records):
        client = record["client_name"]
        inv    = record["invoice_number"]
        status_slot.markdown(
            f'<p style="color:#A89878;font-family:Poppins,sans-serif;font-size:0.8rem;margin:0;">'
            f'⚙ &nbsp; Generating email for &nbsp;'
            f'<span style="color:#D4AF37;font-weight:600;">{client}</span>'
            f' &nbsp;·&nbsp; {inv}</p>',
            unsafe_allow_html=True,
        )
        try:
            stage      = determine_stage(record["days_overdue"], record.get("follow_up_count", 0))
            email_data = generate_email(record, stage)
            status     = send_email(record, stage, email_data, dry_run=st.session_state.dry_run)
        except Exception as e:
            stage      = determine_stage(record["days_overdue"], record.get("follow_up_count", 0))
            email_data = {
                "subject": "Email Generation Failed",
                "body": f"Error: {e}",
                "stage_label": "Error",
                "escalated": False,
            }
            status = "ERROR"

        results.append({
            "invoice_number": record["invoice_number"],
            "client_name":    record["client_name"],
            "client_email":   record.get("client_email", ""),
            "amount":         record["amount"],
            "due_date":       str(record.get("due_date", ""))[:10],
            "days_overdue":   record["days_overdue"],
            "service_type":   record.get("service_type", "—"),
            "stage":          stage,
            "stage_label":    email_data.get("stage_label", "Escalation Flag"),
            "subject":        email_data["subject"],
            "body":           email_data["body"],
            "status":         status,
            "escalated":      email_data.get("escalated", False),
        })
        bar.progress((i + 1) / total_rec, text=f"✓  {i+1} of {total_rec} invoices processed")

    status_slot.empty()
    bar.empty()
    st.session_state.results     = results
    st.session_state.paid_invoices = set()

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.results:
    results    = st.session_state.results
    paid       = st.session_state.paid_invoices
    total      = len(results)
    escalated  = sum(1 for r in results if r["escalated"])
    generated  = total - escalated
    total_val  = sum(r["amount"] for r in results)
    paid_count = len(paid)

    # ── Stage summary pills ──
    stage_counts: dict = {}
    for r in results:
        stage_counts[r["stage"]] = stage_counts.get(r["stage"], 0) + 1

    pills = '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:22px;">'
    for sn in sorted(stage_counts):
        col = STAGE_COLORS.get(sn, "#6A5A3A")
        bg  = STAGE_BG.get(sn, "rgba(106,90,58,0.15)")
        lbl = STAGE_LABELS.get(sn, f"Stage {sn}")
        cnt = stage_counts[sn]
        pills += (
            f'<span style="background:{bg};border:1px solid {col};color:{col};'
            f'padding:4px 16px;border-radius:20px;font-family:Rajdhani,sans-serif;'
            f'font-size:0.65rem;font-weight:700;letter-spacing:2px;text-transform:uppercase;">'
            f'{lbl}: {cnt}</span>'
        )
    pills += '</div>'
    st.markdown(pills, unsafe_allow_html=True)

    # ── KPI cards ──
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        st.markdown(f'<div class="kpi-card"><div class="kpi-val">{total}</div><div class="kpi-label">Total Invoices</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="kpi-card"><div class="kpi-val">{generated}</div><div class="kpi-label">Emails Generated</div></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="kpi-card escalated-kpi"><div class="kpi-val" style="color:#C05050;">{escalated}</div><div class="kpi-label">Escalated</div></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="kpi-card paid-kpi"><div class="kpi-val" style="color:#4CAF82;">{paid_count}</div><div class="kpi-label">Marked Paid</div></div>', unsafe_allow_html=True)
    with k5:
        val_cr = f"₹{total_val/100000:.1f}L"
        st.markdown(f'<div class="kpi-card"><div class="kpi-val">{val_cr}</div><div class="kpi-label">Total Outstanding</div></div>', unsafe_allow_html=True)
    with k6:
        mode_lbl = "DRY RUN" if st.session_state.dry_run else "LIVE"
        st.markdown(f'<div class="kpi-card"><div class="kpi-val" style="font-size:1.2rem;">{mode_lbl}</div><div class="kpi-label">Send Mode</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="orn-sep">✦ &nbsp; ✦ &nbsp; ✦</div>', unsafe_allow_html=True)

    # ── Analytics charts ──
    st.markdown('<div class="section-head">📊 &nbsp; Analytics</div>', unsafe_allow_html=True)
    ch1, ch2 = st.columns(2)

    with ch1:
        stage_rows = []
        for sn in sorted(stage_counts):
            stage_rows.append({
                "Stage":     STAGE_LABELS.get(sn, f"Stage {sn}"),
                "Amount":    sum(r["amount"] for r in results if r["stage"] == sn) / 100000,
                "stage_num": sn,
            })
        sdf = pd.DataFrame(stage_rows)
        fig_bar = go.Figure(go.Bar(
            x=sdf["Amount"],
            y=sdf["Stage"],
            orientation="h",
            marker=dict(
                color=[STAGE_COLORS.get(s, "#6A5A3A") for s in sdf["stage_num"]],
                line=dict(color="#0C0A05", width=1),
            ),
            text=[f"₹{v:.1f}L" for v in sdf["Amount"]],
            textposition="auto",
            textfont=dict(color="#F0EAD6", size=10, family="Rajdhani"),
        ))
        fig_bar.update_layout(
            title=dict(text="Outstanding Amount by Stage (₹ Lakhs)",
                       font=dict(color="#C8B890", size=11, family="Rajdhani"), x=0.01),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(14,11,6,0.6)",
            font=dict(color="#A89878", family="Poppins", size=10),
            margin=dict(l=0, r=10, t=38, b=10),
            xaxis=dict(gridcolor="#1E1608", zerolinecolor="#2E220A", tickfont=dict(size=9)),
            yaxis=dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=9)),
            height=270,
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

    with ch2:
        svc_series = pd.Series([r.get("service_type", "Other") for r in results]).value_counts()
        fig_pie = go.Figure(go.Pie(
            labels=svc_series.index.tolist(),
            values=svc_series.values.tolist(),
            hole=0.52,
            marker=dict(
                colors=GOLD_SHADES[:len(svc_series)],
                line=dict(color="#0C0A05", width=2),
            ),
            textinfo="label+percent",
            textfont=dict(color="#F0EAD6", size=9, family="Poppins"),
            insidetextorientation="radial",
        ))
        fig_pie.add_annotation(
            text="Service<br>Mix", x=0.5, y=0.5, showarrow=False,
            font=dict(color="#6A5A3A", size=10, family="Rajdhani"),
        )
        fig_pie.update_layout(
            title=dict(text="Invoice Distribution by Service Type",
                       font=dict(color="#C8B890", size=11, family="Rajdhani"), x=0.01),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#A89878", family="Poppins", size=10),
            margin=dict(l=0, r=0, t=38, b=10),
            showlegend=False,
            height=270,
        )
        st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

    st.markdown('<div class="orn-sep">— &nbsp; ❋ &nbsp; —</div>', unsafe_allow_html=True)

    # ── Invoice table + Excel export ──
    hdr_col, dl_col = st.columns([5, 1], vertical_alignment="bottom")
    with hdr_col:
        st.markdown('<div class="section-head">📋 &nbsp; Invoice Queue</div>', unsafe_allow_html=True)
    with dl_col:
        # Build Excel workbook
        excel_buf = io.BytesIO()
        summary_rows = []
        email_rows   = []
        for r in results:
            summary_rows.append({
                "Invoice #":    r["invoice_number"],
                "Client":       r["client_name"],
                "Email":        r["client_email"],
                "Service":      r["service_type"],
                "Amount (₹)":  r["amount"],
                "Due Date":     r["due_date"],
                "Days Overdue": r["days_overdue"],
                "Stage":        r["stage_label"],
                "Send Status":  r["status"],
                "Paid":         "Yes" if r["invoice_number"] in paid else "No",
            })
            email_rows.append({
                "Invoice #": r["invoice_number"],
                "Client":    r["client_name"],
                "Subject":   r["subject"],
                "Body":      r["body"],
            })
        with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
            pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Invoice Summary", index=False)
            pd.DataFrame(email_rows).to_excel(writer, sheet_name="Generated Emails", index=False)
        st.download_button(
            label="📥  Download Report",
            data=excel_buf.getvalue(),
            file_name=f"TCI_Credit_Report_{date.today()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    table_rows = []
    for r in results:
        table_rows.append({
            "Invoice #":    r["invoice_number"],
            "Client":       r["client_name"],
            "Service":      r["service_type"],
            "Amount (₹)":  f"₹{r['amount']:,.0f}",
            "Days Overdue": r["days_overdue"],
            "Stage":        r["stage_label"],
            "Status":       "✓ PAID" if r["invoice_number"] in paid else r["status"],
        })
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True, height=420)

    st.markdown('<div class="orn-sep">— &nbsp; ❋ &nbsp; —</div>', unsafe_allow_html=True)

    # ── Generated emails ──
    st.markdown('<div class="section-head">📧 &nbsp; Generated Emails</div>', unsafe_allow_html=True)
    for r in results:
        inv_num  = r["invoice_number"]
        is_paid  = inv_num in paid
        is_esc   = r["escalated"]
        color    = STAGE_COLORS.get(r["stage"], "#6A5A3A")
        badge    = r["stage_label"]
        icon     = "🚨" if is_esc else ("✅" if is_paid else "📩")
        label    = (
            f"{icon}  {inv_num}  ·  {r['client_name']}  ·  "
            f"₹{r['amount']:,.0f}  ·  {r['days_overdue']}d overdue"
            + ("  ·  ✓ PAID" if is_paid else "")
        )
        with st.expander(label):
            top_l, top_r = st.columns([3, 1], vertical_alignment="center")
            with top_l:
                st.markdown(
                    f'<span class="stage-tag" style="color:{color};">{badge}</span>'
                    + (f' &nbsp; <span class="paid-badge">✓ Paid</span>' if is_paid else ""),
                    unsafe_allow_html=True,
                )
            with top_r:
                if not is_paid:
                    if st.button("✓ Mark as Paid", key=f"paid_{inv_num}", use_container_width=True):
                        st.session_state.paid_invoices.add(inv_num)
                        st.rerun()
                else:
                    if st.button("↩ Unmark", key=f"unpaid_{inv_num}", use_container_width=True):
                        st.session_state.paid_invoices.discard(inv_num)
                        st.rerun()

            st.markdown(f"**Subject** &nbsp; `{r['subject']}`")
            edited_body = st.text_area(
                "Email Body",
                value=r["body"],
                height=220,
                key=inv_num,
                label_visibility="collapsed",
            )
            bot_l, bot_r = st.columns([3, 1])
            with bot_l:
                st.caption(f"Send status: {r['status']}  ·  Client: {r['client_email']}")
            with bot_r:
                if not is_esc and not st.session_state.dry_run:
                    if st.button("✉ Send Now", key=f"send_{inv_num}", use_container_width=True):
                        r_copy = dict(r)
                        ed = {"subject": r["subject"], "body": edited_body,
                              "stage_label": r["stage_label"], "escalated": False}
                        new_status = send_email(r_copy, r["stage"], ed, dry_run=False)
                        st.success(f"Sent — {new_status}")

# ── Audit log ─────────────────────────────────────────────────────────────────
st.markdown('<div class="section-head">🗂️ &nbsp; Audit Log</div>', unsafe_allow_html=True)
if st.button("Load Audit Log", key="load_audit"):
    try:
        logs = get_audit_log()
        if logs:
            log_df = pd.DataFrame(logs)[[
                "timestamp", "invoice_number", "client_name", "amount",
                "days_overdue", "stage_label", "subject", "send_status", "dry_run", "escalated"
            ]]
            st.dataframe(log_df, use_container_width=True, hide_index=True)
        else:
            st.info("No records yet — run the agent first.")
    except Exception as e:
        st.error(f"Could not load audit log: {e}")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="tci-footer">
    ✦ &nbsp; Travel Corporation of India &nbsp; ✦ &nbsp; Credit Management Division &nbsp; ✦
    <div style="margin-top:5px;font-size:0.48rem;color:#1E1608;letter-spacing:2px;">
        Celebrating the Heritage &amp; Soul of Incredible India
    </div>
</div>
""", unsafe_allow_html=True)
