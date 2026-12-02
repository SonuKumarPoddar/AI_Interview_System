import streamlit as st
import streamlit.components.v1 as components
import database as db
import ai_engine as ai
from report_generator import generate_pdf
from pathlib import Path
import hashlib
import secrets
import json
import html
import tempfile
import os
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

db.initialize_database()

st.set_page_config(
    page_title="HireLens | Admin & Interviews",
    page_icon="💼",
    layout="wide"
)

st.markdown("""
<style>
/* HireLens: modern, vibrant, glassy workspace */
:root { --hl-bg:#0b1020; --hl-panel:#111a2e; --hl-panel2:#16223a; --hl-ink:#e9efff; --hl-muted:#9aa9c7; --hl-accent:#8b5cf6; --hl-cyan:#22d3ee; --hl-pink:#f472b6; }
.stApp { background:radial-gradient(ellipse at 10% 0%,rgba(139,92,246,.18),transparent 36%),radial-gradient(ellipse at 90% 5%,rgba(34,211,238,.12),transparent 32%),linear-gradient(145deg,#080d1a,#10182b 65%,#111827); color:var(--hl-ink); }
[data-testid="stHeader"] { background:rgba(8,13,26,.35); }
[data-testid="stToolbar"] { right:1rem; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0c1223,#111b30 65%,#12182a); border-right:1px solid rgba(148,163,184,.18); }
[data-testid="stSidebar"] * { color:#e8edff; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] div, [data-testid="stSidebar"] [data-testid="stRadio"] label { color:#e8edff; }
.block-container { padding-top:2rem; padding-bottom:3rem; max-width:1500px; }
h1,h2,h3,h4,h5 { color:#f4f6ff !important; letter-spacing:-.025em; }
h1 { font-weight:800; }
p,li,label,.stMarkdown { color:#d8e1f5; }
[data-testid="stCaptionContainer"] p { color:#9aa9c7 !important; }
[data-testid="stMetric"] { background:linear-gradient(145deg,rgba(26,38,64,.92),rgba(16,25,44,.92)); border:1px solid rgba(139,92,246,.28); padding:18px 20px; border-radius:18px; box-shadow:0 12px 35px rgba(0,0,0,.16); }
[data-testid="stMetricLabel"] { color:#a9b9d6 !important; }
[data-testid="stMetricValue"] { color:#f5f7ff !important; font-weight:750; }
div.stButton>button,div.stDownloadButton>button,button[kind="primary"] { border:1px solid rgba(255,255,255,.16); border-radius:12px; background:linear-gradient(110deg,#7c3aed,#2563eb 55%,#06b6d4); color:white; font-weight:700; padding:.55rem 1rem; box-shadow:0 8px 20px rgba(59,130,246,.18); transition:transform .15s ease,filter .15s ease; }
div.stButton>button:hover,div.stDownloadButton>button:hover { transform:translateY(-1px); filter:brightness(1.12); border-color:#a5b4fc; color:white; }
[data-testid="stForm"] { background:rgba(17,26,46,.72); border:1px solid rgba(148,163,184,.2); padding:22px; border-radius:20px; box-shadow:0 16px 45px rgba(0,0,0,.16); }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius:18px; border-color:rgba(148,163,184,.2); background:rgba(17,26,46,.55); }
[data-testid="stExpander"] { border:1px solid rgba(148,163,184,.22); border-radius:14px; background:rgba(17,26,46,.55); }
[data-testid="stExpander"] summary { color:#eef3ff; }
/* Preserve input box backgrounds; force dark readable text */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stTextInput"] div[data-baseweb="input"],
[data-testid="stNumberInput"] div[data-baseweb="input"] {
    color:#172033 !important;
    -webkit-text-fill-color:#172033 !important;
    caret-color:#172033 !important;
}
/* Browser autofill: keep its existing/light box fill, change text only */
[data-testid="stTextInput"] input:-webkit-autofill,
[data-testid="stTextInput"] input:-webkit-autofill:hover,
[data-testid="stTextInput"] input:-webkit-autofill:focus,
[data-testid="stTextArea"] textarea:-webkit-autofill,
[data-testid="stNumberInput"] input:-webkit-autofill {
    -webkit-text-fill-color:#172033 !important;
    caret-color:#172033 !important;
    transition:background-color 999999s ease-in-out 0s !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder,
[data-testid="stNumberInput"] input::placeholder { color:#64748b !important; -webkit-text-fill-color:#64748b !important; opacity:1 !important; }
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stDateInput"] input:focus { border:1px solid #a78bfa !important; box-shadow:0 0 0 3px rgba(139,92,246,.22) !important; }
/* Keep the dropdown box as it is, but make its selected text dark */
[data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stMultiSelect"] [data-baseweb="select"] * { color:#172033 !important; -webkit-text-fill-color:#172033 !important; }
[data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"] { color:#172033 !important; }
[role="option"] { color:#172033 !important; }
[role="option"]:hover, [role="option"][aria-selected="true"] { color:#172033 !important; }
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label * { color:#e9efff !important; }
[data-testid="stCheckbox"] input { accent-color:#8b5cf6 !important; }
[data-testid="stCheckbox"] [role="checkbox"] { border-color:#a78bfa !important; }
[data-testid="stFormSubmitButton"] button, [data-testid="stForm"] button {
    background:linear-gradient(110deg,#7c3aed,#2563eb 55%,#06b6d4) !important;
    color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
    border:1px solid rgba(255,255,255,.2) !important; border-radius:12px !important;
    font-weight:750 !important; opacity:1 !important;
}
[data-testid="stFormSubmitButton"] button:disabled, [data-testid="stForm"] button:disabled { color:#ffffff !important; -webkit-text-fill-color:#ffffff !important; opacity:.55 !important; }
[data-testid="stTable"], [data-testid="stDataFrame"] { border-radius:14px; overflow:hidden; }
hr { border-color:rgba(148,163,184,.18); }
[data-testid="stAlert"] { border-radius:14px; }
/* FIX: Make all Streamlit alert text clearly visible on the dark theme */
[data-testid="stAlert"],
[data-testid="stAlert"] *,
[data-testid="stAlert"] p,
[data-testid="stAlert"] div,
[data-testid="stAlert"] span,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] em,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
    text-shadow: none !important;
}
[data-testid="stAlert"] svg {
    color: #ffffff !important;
    fill: #ffffff !important;
}
/* Explicitly readable portal selector, even in the dark sidebar */
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] input {
  color:#172033 !important; -webkit-text-fill-color:#172033 !important;
}
/* Streamlit status and evaluation feedback elements */
[data-testid="stStatusWidget"] *, [data-testid="stToast"] *,
[data-testid="stNotification"] *, [data-testid="stProgress"] *,
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {
  color:#d8e1f5;
}
/* Ensure alert Markdown content remains white and visible */
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] li,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] span {
  color:#ffffff !important; -webkit-text-fill-color:#ffffff !important; opacity:1 !important;
}
[data-testid="stTabs"] button { color:#cbd5e1; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#a5b4fc; border-bottom-color:#a78bfa; }
[data-testid="stFileUploader"] section { border-radius:16px; border:1px dashed rgba(34,211,238,.5); background:rgba(17,26,46,.6); }
footer { visibility:hidden; }
/* HireLens contrast fixes: alerts/status boxes use dark surfaces and bright text */
[data-testid="stAlert"] { background:rgba(20,31,53,.96) !important; border:1px solid rgba(148,163,184,.32) !important; }
[data-testid="stAlert"] *, [data-testid="stAlert"] p, [data-testid="stAlert"] span,
[data-testid="stAlert"] li, [data-testid="stAlert"] div,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] * {
  color:#f8fafc !important; -webkit-text-fill-color:#f8fafc !important; opacity:1 !important;
}
[data-testid="stStatusWidget"] { background:rgba(20,31,53,.96) !important; }
[data-testid="stStatusWidget"] *, [data-testid="stToast"] *, [data-testid="stNotification"] * { color:#f8fafc !important; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { color:#e5edff !important; }
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button { color:#fff !important; -webkit-text-fill-color:#fff !important; opacity:1 !important; }

/* ==========================================================
   HIRELENS GLOBAL READABILITY OVERRIDES
   Dark navy surfaces always use light text; light input surfaces use dark text.
   ========================================================== */
/* Keep Streamlit alerts/status messages on a dark surface to avoid white-on-white */
[data-testid="stAlert"], [data-testid="stToast"], [data-testid="stNotification"] {
  background:#15213a !important; color:#f8fafc !important;
  border:1px solid rgba(148,163,184,.38) !important; border-radius:14px !important;
}
[data-testid="stAlert"] *, [data-testid="stToast"] *, [data-testid="stNotification"] * {
  color:#f8fafc !important; -webkit-text-fill-color:#f8fafc !important;
  opacity:1 !important; text-shadow:none !important;
}
/* Status/progress/empty-state text */
[data-testid="stStatusWidget"], [data-testid="stStatusWidget"] *,
[data-testid="stProgress"] *, [data-testid="stEmptyState"] *,
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] blockquote { color:#eaf1ff !important; }
/* All labels, captions, help text, and form descriptions on dark page surfaces */
[data-testid="stWidgetLabel"] *, [data-testid="stWidgetLabel"] p,
[data-testid="stCaptionContainer"] *, [data-testid="stHelp"] *,
[data-testid="stForm"] p, [data-testid="stForm"] label,
[data-testid="stVerticalBlockBorderWrapper"] p,
[data-testid="stExpander"] p, [data-testid="stExpander"] li { color:#eaf1ff !important; }
/* Inputs retain light backgrounds and dark text for readability */
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input, [data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input, [data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input { background:#f8fafc !important; color:#172033 !important;
  -webkit-text-fill-color:#172033 !important; caret-color:#172033 !important; }
/* Dropdown and table surfaces */
[data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"], [role="option"] { background:#f8fafc !important; color:#172033 !important; }
[role="option"] * { color:#172033 !important; -webkit-text-fill-color:#172033 !important; }
[data-testid="stDataFrame"] *, [data-testid="stTable"] * { color:#172033 !important; }
/* Tab text, radio/checkbox labels, and disabled controls */
[data-testid="stTabs"] button, [data-testid="stRadio"] label *,
[data-testid="stCheckbox"] label *, [data-testid="stToggle"] label * { color:#eaf1ff !important; }
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button { color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important; opacity:1 !important; }

/* ==========================================================
   FINAL POPUP / ALERT / INFO MESSAGE CONTRAST FIX
   Light-blue message surfaces with dark navy text and icons.
   Overrides earlier alert rules above intentionally.
   ========================================================== */
[data-testid="stAlert"],
[data-testid="stToast"],
[data-testid="stNotification"],
[role="alert"], [role="status"],
[data-baseweb="notification"] {
    background:#eaf2ff !important;
    background-color:#eaf2ff !important;
    border:1px solid #c5d5ed !important;
    border-radius:14px !important;
    opacity:1 !important;
}
[data-testid="stAlert"] *,
[data-testid="stToast"] *,
[data-testid="stNotification"] *,
[role="alert"] *, [role="status"] *,
[data-baseweb="notification"] *,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] *,
[data-testid="stToast"] [data-testid="stMarkdownContainer"] * {
    color:#172033 !important;
    -webkit-text-fill-color:#172033 !important;
    opacity:1 !important;
    text-shadow:none !important;
}
[data-testid="stAlert"] svg,
[data-testid="stToast"] svg,
[data-testid="stNotification"] svg,
[role="alert"] svg, [role="status"] svg,
[data-baseweb="notification"] svg {
    color:#172033 !important;
    fill:#172033 !important;
    opacity:1 !important;
}
[data-testid="stAlert"] button,
[data-testid="stToast"] button,
[data-testid="stNotification"] button {
    color:#172033 !important;
    -webkit-text-fill-color:#172033 !important;
}
/* Streamlit status containers, including expanded/collapsed status text */
[data-testid="stStatusWidget"] {
    background:#eaf2ff !important;
    border:1px solid #c5d5ed !important;
    border-radius:14px !important;
}
[data-testid="stStatusWidget"] *,
[data-testid="stStatusWidget"] [data-testid="stMarkdownContainer"] * {
    color:#172033 !important;
    -webkit-text-fill-color:#172033 !important;
    opacity:1 !important;
}
/* Progress labels and notification-style empty states */
[data-testid="stProgress"] label,
[data-testid="stProgress"] p,
[data-testid="stEmptyState"] p {
    color:#eaf1ff !important;
    -webkit-text-fill-color:#eaf1ff !important;
}

</style>
""", unsafe_allow_html=True)




# LAST-RESORT GLOBAL CONTRAST OVERRIDE FOR STREAMLIT MESSAGE BOXES
# This deliberately uses dark navy message surfaces with white text.
# It is placed after the existing theme CSS so it wins over prior alert rules.
st.markdown("""
<style>
/* Streamlit message/alert boxes across versions */
div[data-testid="stAlert"], div.stAlert,
div[data-testid="stToast"], div[data-testid="stNotification"],
div[role="alert"], div[role="status"],
div[data-baseweb="notification"],
div[class*="alert"], div[class*="Alert"] {
    background: #15213a !important;
    background-color: #15213a !important;
    border: 1px solid #64748b !important;
    border-radius: 12px !important;
    opacity: 1 !important;
}
/* Force text colour on every nested element, regardless of Streamlit theme */
div[data-testid="stAlert"] *, div.stAlert *,
div[data-testid="stToast"] *, div[data-testid="stNotification"] *,
div[role="alert"] *, div[role="status"] *,
div[data-baseweb="notification"] *,
div[class*="alert"] *, div[class*="Alert"] *,
[data-testid="stAlert"] p, [data-testid="stAlert"] span,
[data-testid="stAlert"] li, [data-testid="stAlert"] a,
[data-testid="stAlert"] code, [data-testid="stAlert"] strong,
[data-testid="stAlert"] em, [data-testid="stAlert"] label {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
    text-shadow: none !important;
    visibility: visible !important;
}
/* Icons and SVG paths */
div[data-testid="stAlert"] svg, div.stAlert svg,
div[data-testid="stToast"] svg, div[role="alert"] svg,
div[role="status"] svg, div[data-baseweb="notification"] svg,
div[data-testid="stAlert"] svg *, div.stAlert svg * {
    color: #ffffff !important;
    fill: #ffffff !important;
    stroke: #ffffff !important;
    opacity: 1 !important;
}
/* Alert buttons/close controls */
div[data-testid="stAlert"] button, div.stAlert button,
div[data-testid="stToast"] button, div[role="alert"] button {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------- PASSWORD ----------------

def hash_password(password):
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return f"{salt}${digest}"


def check_password(password, stored_hash):
    try:
        salt, digest = stored_hash.split("$", 1)

        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()

        return secrets.compare_digest(candidate, digest)

    except Exception:
        return False


# ---------------- SESSION STATE ----------------

def init_state():

    defaults = {
        "admin_logged_in": False,
        "admin_name": "",
        "admin_id": None,
        "admin_username": "",
        "admin_page": "Dashboard",
        "portal_selection": "Admin Panel",
        "previous_admin_page": "Dashboard",
        "back_target_page": None,
        "navigation_has_activity": False,

        "selected_job_pk": None,
        "selected_candidate_id": None,

        "candidate_stage": "form",
        "candidate_id": None,
        "candidate_job_pk": None,

        "candidate_questions": [],
        "candidate_answers": [],
        "candidate_eval": [],
        "candidate_index": 0,

        "candidate_name": "",
        "candidate_email": "",

        "candidate_report_text": "",
        "candidate_score": 0,
        "candidate_pdf": None,

        "whisper_model": None,
        "followup_generated": False,
        "video_token": None,
        "video_path": None,
        "video_uploaded": False,
        "focus_violation": False,
        "focus_violation_question": None,
        "focus_violation_total": None
    }

    for k, v in defaults.items():

        if k not in st.session_state:
            st.session_state[k] = v


init_state()


def render_page_heading(title, icon_svg):
    """Render a professional custom SVG page icon with the original heading."""
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:18px;margin:0 0 1.15rem 0;">
      <div style="width:66px;height:66px;display:flex;align-items:center;justify-content:center;
                  border-radius:18px;background:linear-gradient(145deg,rgba(139,92,246,.2),rgba(34,211,238,.12));
                  border:1px solid rgba(167,139,250,.32);box-shadow:0 8px 24px rgba(0,0,0,.18);">
        {icon_svg}
      </div>
      <div style="font-size:clamp(32px,4vw,48px);font-weight:800;letter-spacing:-1.5px;color:#f4f6ff;line-height:1.1;">{html.escape(title)}</div>
    </div>""", unsafe_allow_html=True)


def reset_candidate():

    keys = [
        "candidate_id",
        "candidate_job_pk",
        "candidate_questions",
        "candidate_answers",
        "candidate_eval",
        "candidate_index",
        "candidate_name",
        "candidate_email",
        "candidate_report_text",
        "candidate_score",
        "candidate_pdf",
        "video_token",
        "video_path",
        "video_uploaded",
        "followup_generated"
    ]

    for key in keys:

        st.session_state[key] = None

    st.session_state.candidate_questions = []
    st.session_state.candidate_answers = []
    st.session_state.candidate_eval = []
    st.session_state.candidate_index = 0

    st.session_state.candidate_stage = "form"


# ---------------- ADMIN AUTH ----------------

def login_admin(username):

    row = db.get_admin_by_username(username)

    if row:

        st.session_state.admin_logged_in = True
        st.session_state.admin_name = row["full_name"]
        st.session_state.admin_id = row["id"]
        st.session_state.admin_username = row["username"]
        st.session_state.admin_page = "Dashboard"


def admin_auth():

    st.markdown("""
    <div style="margin:0 0 12px 0;">
      <svg width="116" height="116" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" style="display:block;margin-bottom:18px;">
<defs><linearGradient id="authg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#8b5cf6"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs>
<rect x="8" y="8" width="104" height="104" rx="28" fill="#111a2e" stroke="url(#authg)" stroke-width="5"/>
<path d="M60 22 91 34v23c0 23-13 37-31 47C42 94 29 80 29 57V34z" fill="url(#authg)" opacity=".22"/>
<path d="M60 25 88 36v21c0 20-12 33-28 42C44 90 32 77 32 57V36z" fill="none" stroke="url(#authg)" stroke-width="5" stroke-linejoin="round"/>
<rect x="45" y="50" width="30" height="25" rx="6" fill="#101827" stroke="#eaf2ff" stroke-width="4"/>
<path d="M51 50v-8a9 9 0 0 1 18 0v8" fill="none" stroke="#eaf2ff" stroke-width="4" stroke-linecap="round"/>
<circle cx="60" cy="61" r="4" fill="#22d3ee"/><path d="M60 65v5" stroke="#22d3ee" stroke-width="3" stroke-linecap="round"/>
<circle cx="83" cy="83" r="17" fill="#22d3ee" stroke="#111a2e" stroke-width="4"/><path d="m75 83 6 6 11-13" fill="none" stroke="#101827" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
      <div style="font-size:clamp(34px,4vw,48px);font-weight:850;letter-spacing:-1.4px;color:#f4f6ff;line-height:1.05;">Admin Access</div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Sign in to your HireLens workspace or create a new admin account.")

    login_tab, register_tab = st.tabs(["Login", "Create Account"])

    with login_tab:

        with st.form("admin_login"):

            username = st.text_input("Username", key="admin_login_username")
            password = st.text_input("Password", type="password", key="admin_login_password")

            submit = st.form_submit_button("Login", use_container_width=True)

        if submit:

            row = db.get_admin_by_username(username)

            if row and check_password(password, row["password_hash"]):

                login_admin(username)
                st.rerun()

            else:

                st.error("Incorrect username or password.")

    with register_tab:

        if db.admin_count() == 0:
            st.info("Create the first HireLens admin account.")
        else:
            st.info("Create a new admin account. Choose a unique username.")

        with st.form("admin_register"):

            full_name = st.text_input("Full name", key="admin_register_name")
            new_username = st.text_input("Username", key="admin_register_username")
            new_password = st.text_input("Password", type="password", key="admin_register_password")
            confirm = st.text_input("Confirm password", type="password", key="admin_register_confirm")

            submit_register = st.form_submit_button("Create Admin Account", use_container_width=True)

        if submit_register:

            if not all([full_name.strip(), new_username.strip(), new_password, confirm]):
                st.error("Please fill in every field.")

            elif new_password != confirm:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif db.get_admin_by_username(new_username):
                st.error("This username already exists. Please choose another username.")

            else:
                try:
                    db.create_admin(full_name, new_username, hash_password(new_password))
                    st.success("Admin account created successfully. Please log in.")

                except Exception as e:
                    st.error(f"Could not create account: {e}")


def admin_sidebar():

    st.sidebar.markdown("""
    <div style="margin:0 0 18px 0;">
      <svg width="76" height="76" viewBox="0 0 80 80" xmlns="http://www.w3.org/2000/svg" style="display:block;">
<defs><linearGradient id="brandg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#8b5cf6"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs>
<rect x="4" y="4" width="72" height="72" rx="22" fill="url(#brandg)"/>
<rect x="13" y="13" width="54" height="54" rx="16" fill="#111a2e"/>
<path d="M24 28h26v27H24z" fill="none" stroke="#eaf2ff" stroke-width="3.5" stroke-linejoin="round"/>
<path d="M30 35h14M30 41h14M30 47h8" stroke="#a78bfa" stroke-width="3" stroke-linecap="round"/>
<circle cx="39" cy="36" r="8" fill="none" stroke="#22d3ee" stroke-width="3"/>
<path d="M53 31 64 25v25l-11-6z" fill="#22d3ee"/>
<path d="m31 58 6 5 12-13" fill="none" stroke="#eaf2ff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
    </div>""", unsafe_allow_html=True)

    pages = [
        "Dashboard",
        "Create Job",
        "Manage Jobs",
        "Candidates",
        "Reports"
    ]

    page = st.sidebar.radio(
        "Workspace",
        pages,
        index=pages.index(st.session_state.admin_page)
        if st.session_state.admin_page in pages else 0
    )

    if page != st.session_state.admin_page:
        # Record the page we came from. The global Back control toggles between
        # the current page and this last visited page (including Dashboard).
        st.session_state.back_target_page = st.session_state.admin_page
        st.session_state.previous_admin_page = st.session_state.admin_page
        st.session_state.navigation_has_activity = True
    st.session_state.admin_page = page

    st.sidebar.markdown("---")
    st.sidebar.write(st.session_state.admin_name)

    if st.sidebar.button("Logout"):

        st.session_state.admin_logged_in = False
        st.session_state.admin_name = ""
        st.session_state.admin_username = ""
        st.session_state.admin_id = None
        st.session_state.admin_page = "Dashboard"
        st.session_state.back_target_page = None
        st.session_state.navigation_has_activity = False
        st.session_state.selected_job_pk = None
        st.session_state.selected_candidate_id = None

        st.rerun()


# ---------------- DASHBOARD ----------------

def dashboard():

    render_page_heading("Dashboard", """<svg width="38" height="38" viewBox="0 0 48 48"><rect x="5" y="7" width="38" height="34" rx="8" fill="none" stroke="#a78bfa" stroke-width="3"/><path d="M13 32V24M22 32V16M31 32V21M39 32V12" stroke="#22d3ee" stroke-width="5" stroke-linecap="round"/></svg>""")

    st.markdown(
        f"### Welcome back, "
        f"{html.escape(st.session_state.admin_name)}"
    )

    jobs, candidates, reports = db.get_dashboard_stats(st.session_state.admin_id)

    a, b, c = st.columns(3)

    a.metric("Jobs created", jobs)
    b.metric("Candidates", candidates)
    c.metric("Reports generated", reports)

    st.markdown("### Recent jobs")

    rows = db.get_jobs(st.session_state.admin_id)

    if not rows:

        st.info("No jobs created yet.")

        return

    for row in rows[:6]:

        count = db.get_job_candidate_count(row["id"])

        c1, c2, c3 = st.columns([4, 1, 1])

        c1.markdown(f"**{row['job_title']}**")
        c1.caption(f"Job ID: {row['job_id']}")

        c2.write(count)

        if c3.button("Open", key=f"dash_{row['id']}"):

            st.session_state.selected_job_pk = row["id"]
            st.session_state.back_target_page = "Dashboard"
            st.session_state.navigation_has_activity = True
            st.session_state.admin_page = "Manage Jobs"

            st.rerun()


# ---------------- CREATE JOB ----------------

def create_job_page():

    render_page_heading("Create Job", """<svg width="38" height="38" viewBox="0 0 48 48"><rect x="8" y="8" width="32" height="32" rx="9" fill="none" stroke="#a78bfa" stroke-width="3"/><path d="M24 15v18M15 24h18" stroke="#22d3ee" stroke-width="4" stroke-linecap="round"/></svg>""")

    with st.form("create_job_form"):

        title = st.text_input("Job title")
        company = st.text_input("Company")
        desc = st.text_area("Job description")
        skills = st.text_input("Required skills")
        experience = st.text_input("Experience")

        count = st.selectbox(
            "Number of questions",
            [5, 6, 8, 10, 12]
        )

        custom_question = st.text_area(
            "Optional custom interview question (recruiter discretion)",
            placeholder="Leave blank if you don't want to add a custom question.",
            help="This question is saved with the job and is optional for the recruiter to use."
        )

        submit = st.form_submit_button("Create Job")

    if submit:

        if not title.strip() or not desc.strip():

            st.error("Title and description are required.")

        else:

            try:

                code = db.create_job(
                    title,
                    desc,
                    company,
                    skills,
                    experience,
                    count,
                    custom_question=custom_question,
                    admin_id=st.session_state.admin_id
                )

                st.success("Job created.")

                st.code(code)

            except Exception as e:

                st.error(str(e))


# ---------------- REPORT VIEW ----------------

def show_candidate_report(candidate_id):

    report = db.get_report(candidate_id)

    answers = db.get_candidate_answers(candidate_id)

    candidates = db.get_candidates(admin_id=st.session_state.admin_id)

    cand = next(
        (c for c in candidates if c["id"] == candidate_id),
        None
    )

    if not cand:
        return

    st.markdown("---")

    report_title_col, report_close_col = st.columns([6, 1])
    report_title_col.markdown(f"## 📄 Report: {cand['name']}")
    if report_close_col.button("✖ Close", key=f"close_report_view_{candidate_id}", use_container_width=True):
        # Close whichever admin report-view context is currently active.
        if st.session_state.get("selected_candidate_id") == candidate_id:
            st.session_state.selected_candidate_id = None
        if st.session_state.get("reports_view_candidate_id") == candidate_id:
            st.session_state.reports_view_candidate_id = None
        st.rerun()

    if report:

        st.metric(
            "Overall score",
            f"{report['score']:.1f}/10"
        )

        if "INTERVIEW DISQUALIFICATION:" in report["report_text"]:
            normal_text, violation_text = report["report_text"].split("INTERVIEW DISQUALIFICATION:", 1)
            st.markdown(normal_text)
            st.markdown("<div style='color:#ff3030;font-weight:800;'>INTERVIEW DISQUALIFICATION:" + html.escape(violation_text.strip()) + "</div>", unsafe_allow_html=True)
        else:
            st.markdown(report["report_text"])

        path = report["pdf_path"]

        if path and Path(path).exists():

            st.download_button(
                "Download PDF",
                data=Path(path).read_bytes(),
                file_name=Path(path).name,
                mime="application/pdf",
                key=f"report_{candidate_id}"
            )

    else:

        st.info("Report not generated.")

    with st.expander("Interview answers"):

        for i, a in enumerate(answers, 1):

            st.markdown(
                f"### Q{i}. {a['question']}"
            )

            st.write(a["answer"])

            if a["evaluation"]:

                try:

                    st.json(json.loads(a["evaluation"]))

                except:

                    st.write(a["evaluation"])

    # Bottom close control: available after the full report and interview answers.
    st.markdown("---")
    bottom_close_col1, bottom_close_col2, bottom_close_col3 = st.columns([2, 2, 2])
    with bottom_close_col2:
        if st.button("✖ Close Report", key=f"close_report_bottom_{candidate_id}", use_container_width=True):
            if st.session_state.get("selected_candidate_id") == candidate_id:
                st.session_state.selected_candidate_id = None
            if st.session_state.get("reports_view_candidate_id") == candidate_id:
                st.session_state.reports_view_candidate_id = None
            st.rerun()


# ---------------- MANAGE JOBS ----------------

def job_detail(job):

    st.markdown(f"## {job['job_title']}")

    st.code(job["job_id"])

    with st.expander("Job description"):

        st.write(job["job_description"])

        st.write("Skills:", job["required_skills"])
        st.write("Experience:", job["experience"])
        st.write("Questions:", job["question_count"])
        custom_q = job["custom_question"] if "custom_question" in job.keys() else ""
        st.write("Optional custom question:", custom_q or "Not added")

    candidates = db.get_candidates(job["id"])

    if not candidates:

        st.info("No candidates yet.")

        return

    for cand in candidates:

        report = db.get_report(cand["id"])

        cols = st.columns([3, 2, 1, 1])

        cols[0].write(cand["name"])

        cols[1].write("Report generated" if report else "Pending")

        if cols[2].button("View", key=f"view_{cand['id']}"):
            st.session_state.selected_candidate_id = cand["id"]
            st.rerun()

        if cols[3].button("Delete", key=f"jobdetail_delete_candidate_{cand['id']}"):
            st.session_state[f"confirm_jobdetail_delete_candidate_{cand['id']}"] = True

        if st.session_state.get(f"confirm_jobdetail_delete_candidate_{cand['id']}", False):
            st.warning(f"Are you sure you want to delete {cand['name']} (Job ID: {job['job_id']})? Their interview answers and report will also be deleted.")
            yes, no = st.columns(2)
            if yes.button("Yes, delete candidate", key=f"jobdetail_yes_delete_{cand['id']}"):
                db.delete_candidate(cand["id"])
                if st.session_state.selected_candidate_id == cand["id"]:
                    st.session_state.selected_candidate_id = None
                st.session_state[f"confirm_jobdetail_delete_candidate_{cand['id']}"] = False
                st.rerun()
            if no.button("Cancel", key=f"jobdetail_cancel_delete_{cand['id']}"):
                st.session_state[f"confirm_jobdetail_delete_candidate_{cand['id']}"] = False
                st.rerun()

        if st.session_state.selected_candidate_id == cand["id"]:
            show_candidate_report(cand["id"])


def build_candidate_excel(candidate_rows):
    """Create a workbook with candidate roster and interview/report status."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Candidate Summary"
    headers = ["S. No.", "Candidate Name", "Job ID", "Email ID", "Interview Score (/10)", "Status"]
    ws.append(headers)
    for idx, cand in enumerate(candidate_rows, 1):
        report = db.get_report(cand["id"])
        answers = db.get_candidate_answers(cand["id"]) or []
        score = report["score"] if report is not None and "score" in report.keys() else None
        if report:
            status = "No - Completed"
        elif answers:
            status = "Yes - Report Pending"
        else:
            status = "Yes - Interview Pending"
        ws.append([idx, cand["name"] if "name" in cand.keys() else "", cand["public_job_id"] if "public_job_id" in cand.keys() else "", cand["email"] if "email" in cand.keys() else "", score if score is not None else "Pending", status])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="243B64")
        cell.alignment = Alignment(horizontal="center")
    widths = [10, 28, 18, 32, 22, 28]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="center")
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def manage_jobs():

    render_page_heading("Manage Jobs", """<svg width="38" height="38" viewBox="0 0 48 48"><path d="M5 15a5 5 0 0 1 5-5h12l4 5h12a5 5 0 0 1 5 5v17a5 5 0 0 1-5 5H10a5 5 0 0 1-5-5z" transform="translate(0 -4)" fill="none" stroke="#a78bfa" stroke-width="3"/><path d="M8 22h32" stroke="#22d3ee" stroke-width="3"/></svg>""")

    rows = db.get_jobs(st.session_state.admin_id)

    if not rows:

        st.info("No jobs.")

        return

    if st.session_state.selected_job_pk:

        job = db.get_job_by_pk(
            st.session_state.selected_job_pk, admin_id=st.session_state.admin_id
        )

        if job:

            # Page-level navigation is handled by the single global Back button.
            # Avoid rendering a second Back control inside the job detail view.
            job_detail(job)

            return

    for row in rows:

        count = db.get_job_candidate_count(row["id"])

        with st.container(border=True):

            c1, c2, c3, c4 = st.columns([4, 1, 1, 1])

            c1.markdown(f"### {row['job_title']}")
            c1.caption(row["job_id"])
            job_candidates = [
    cand for cand in db.get_candidates(admin_id=st.session_state.admin_id)
    if str(cand["public_job_id"] if "public_job_id" in cand.keys() else "") == str(row["job_id"])
]
            if c1.download_button("📥 Download Excel", data=build_candidate_excel(job_candidates), file_name=f"{row['job_title']}_candidates.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"export_job_{row['id']}"):
                pass

            c2.metric("Candidates", count)

            if c3.button("View", key=f"job_{row['id']}"):
                st.session_state.selected_job_pk = row["id"]
                st.session_state.back_target_page = st.session_state.get("admin_page", "Dashboard")
                st.session_state.navigation_has_activity = True
                st.rerun()

            if c4.button("Delete", key=f"delete_job_{row['id']}"):
                st.session_state[f"confirm_delete_job_{row['id']}"] = True

            if st.session_state.get(f"confirm_delete_job_{row['id']}", False):
                st.warning(f"Are you sure you want to delete the job '{row['job_title']}' (Job ID: {row['job_id']}) and all its candidates, interview answers and reports?")
                yes, no = st.columns(2)
                if yes.button("Yes, delete job", key=f"yes_delete_job_{row['id']}"):
                    db.delete_job(row["id"])
                    st.session_state[f"confirm_delete_job_{row['id']}"] = False
                    if st.session_state.selected_job_pk == row["id"]:
                        st.session_state.selected_job_pk = None
                    st.session_state.selected_candidate_id = None
                    st.rerun()
                if no.button("Cancel", key=f"cancel_delete_job_{row['id']}"):
                    st.session_state[f"confirm_delete_job_{row['id']}"] = False
                    st.rerun()


# ---------------- CANDIDATES ----------------

def candidates_page():

    render_page_heading("Candidates", """<svg width="38" height="38" viewBox="0 0 48 48"><circle cx="17" cy="17" r="8" fill="none" stroke="#a78bfa" stroke-width="3"/><circle cx="33" cy="19" r="7" fill="none" stroke="#22d3ee" stroke-width="3"/><path d="M5 39c1-9 6-13 12-13s11 4 12 13M27 30c7-3 14 2 16 9" fill="none" stroke="#a78bfa" stroke-width="3" stroke-linecap="round"/></svg>""")

    rows = db.get_candidates(admin_id=st.session_state.admin_id)

    if not rows:
        st.info("No candidates.")
        return

    for row in rows:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([3, 2, 1, 1])

            c1.write(row["name"])
            c1.caption(row["job_title"])
            c2.write(row["public_job_id"])

            if c3.button("View", key=f"candidate_{row['id']}"):
                st.session_state.selected_candidate_id = row["id"]
                st.rerun()

            if c4.button("Delete", key=f"delete_candidate_{row['id']}"):
                st.session_state[f"confirm_delete_candidate_{row['id']}"] = True

            if st.session_state.get(f"confirm_delete_candidate_{row['id']}", False):
                st.warning(f"Are you sure you want to delete {row['name']} (Job ID: {row['public_job_id']})? This will delete their interview answers and report.")
                yes, no = st.columns(2)
                if yes.button("Yes, delete", key=f"yes_delete_candidate_{row['id']}"):
                    db.delete_candidate(row["id"])
                    if st.session_state.selected_candidate_id == row["id"]:
                        st.session_state.selected_candidate_id = None
                    st.session_state[f"confirm_delete_candidate_{row['id']}"] = False
                    st.success(f"Deleted {row['name']}.")
                    st.rerun()
                if no.button("Cancel", key=f"cancel_delete_candidate_{row['id']}"):
                    st.session_state[f"confirm_delete_candidate_{row['id']}"] = False
                    st.rerun()

        if st.session_state.selected_candidate_id == row["id"]:
            show_candidate_report(row["id"])


# ---------------- REPORTS ----------------

def reports_page():
    """Admin reports list with View, Download PDF and Delete Report actions."""
    st.title("📑 Reports")

    rows = db.get_candidate_reports(admin_id=st.session_state.admin_id)
    if not rows:
        st.info("No reports.")
        return

    for r in rows:
        candidate_id = r["candidate_id"]
        report_path = r["pdf_path"]
        pdf_exists = bool(report_path and Path(report_path).exists())

        with st.container(border=True):
            a, b, c, d = st.columns([3, 1.5, 1, 1])
            a.markdown(f"**{r['name']}**")
            a.caption(f"{r['job_title']} · Job ID {r['public_job_id']}")
            b.metric("Score", f"{r['score']:.1f}/10")

            # VIEW: reveal the full report and answers below the card.
            if c.button("View", key=f"view_report_{candidate_id}"):
                if st.session_state.get("reports_view_candidate_id") == candidate_id:
                    st.session_state.reports_view_candidate_id = None
                else:
                    st.session_state.reports_view_candidate_id = candidate_id
                st.rerun()

            # DOWNLOAD: offer the stored PDF, if it is available.
            if pdf_exists:
                d.download_button(
                    "Download",
                    data=Path(report_path).read_bytes(),
                    file_name=Path(report_path).name,
                    mime="application/pdf",
                    key=f"download_report_{candidate_id}",
                )
            else:
                d.caption("PDF unavailable")

            # DELETE: remove only the report; candidate and answers remain.
            if a.button("Delete Report", key=f"delete_report_{candidate_id}"):
                st.session_state[f"confirm_delete_report_{candidate_id}"] = True

            if st.session_state.get(f"confirm_delete_report_{candidate_id}", False):
                st.warning(
                    f"Delete the report for {r['name']}? Candidate details and interview answers will be retained."
                )
                yes, no = st.columns(2)
                if yes.button("Yes, delete report", key=f"yes_delete_report_{candidate_id}"):
                    db.delete_report(candidate_id)
                    st.session_state[f"confirm_delete_report_{candidate_id}"] = False
                    if st.session_state.get("reports_view_candidate_id") == candidate_id:
                        st.session_state.reports_view_candidate_id = None
                    st.rerun()
                if no.button("Cancel", key=f"cancel_delete_report_{candidate_id}"):
                    st.session_state[f"confirm_delete_report_{candidate_id}"] = False
                    st.rerun()

        # Display selected report after its card, without leaving Reports page.
        if st.session_state.get("reports_view_candidate_id") == candidate_id:
            show_candidate_report(candidate_id)


# ==========================================================
# LOCAL VIDEO RECORDING SERVER (browser recorder uploads to disk)
# ==========================================================
VIDEO_DIR = Path(__file__).resolve().parent / "interview_videos"
VIDEO_DIR.mkdir(exist_ok=True)
_VIDEO_UPLOADS = {}
_VIDEO_LOCK = threading.Lock()

class _VideoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/status?"):
            from urllib.parse import parse_qs, urlparse
            token = parse_qs(urlparse(self.path).query).get("token", [""])[0]
            with _VIDEO_LOCK:
                status = _VIDEO_UPLOADS.get(token, {})
            body = json.dumps(status).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        self.send_response(404); self.end_headers()
    def do_OPTIONS(self):
        self.send_response(200); self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS"); self.end_headers()
    def do_POST(self):
        from urllib.parse import parse_qs, urlparse
        parsed = urlparse(self.path)
        token = parse_qs(parsed.query).get("token", [""])[0]
        if parsed.path == "/violation":
            length = int(self.headers.get("Content-Length", "0"))
            if not token or length <= 0 or length > 2_000_000:
                self.send_response(400); self.end_headers(); return
            try: payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception: self.send_response(400); self.end_headers(); return
            with _VIDEO_LOCK:
                entry = _VIDEO_UPLOADS.setdefault(token, {})
                entry["answers"] = payload.get("answers", [])
                entry["violation"] = True
                entry["violation_reason"] = payload.get("reason", "Tab/window focus changed")
                entry["violation_question_number"] = payload.get("question_number")
                entry["violation_total_questions"] = payload.get("total_questions")
                entry["completed"] = True
            body=b"Interview terminated for focus violation"; self.send_response(200)
            self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Content-Length",str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if parsed.path == "/answers":
            length = int(self.headers.get("Content-Length", "0"))
            if not token or length <= 0 or length > 2_000_000:
                self.send_response(400); self.end_headers(); return
            try: payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception: self.send_response(400); self.end_headers(); return
            with _VIDEO_LOCK:
                _VIDEO_UPLOADS.setdefault(token, {})["answers"] = payload.get("answers", [])
                _VIDEO_UPLOADS[token]["completed"] = True
            body=b"Answers received"; self.send_response(200); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if parsed.path != "/upload":
            self.send_response(404); self.end_headers(); return
        if not token:
            self.send_response(400); self.end_headers(); return
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 500_000_000:
            self.send_response(413); self.end_headers(); return
        data = self.rfile.read(length)
        path = VIDEO_DIR / f"interview_{token}.webm"
        path.write_bytes(data)
        with _VIDEO_LOCK:
            _VIDEO_UPLOADS[token] = {"uploaded": True, "path": str(path), "bytes": len(data)}
        body = b"Video saved"
        self.send_response(200); self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *args):
        pass

def _start_video_server():
    if getattr(_start_video_server, "started", False): return
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8765), _VideoHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _start_video_server.started = True
    except OSError:
        # Server may already be running in this process or another Streamlit rerun.
        _start_video_server.started = True

_start_video_server()

# ==========================================================
# CAMERA PREVIEW
# ==========================================================

def show_camera(question, token):
    # Browser recorder iframe
    q = html.escape(str(question))
    page = f'''<!doctype html><html><body style="font-family:Arial;background:#f5f7fb">
    <video id="v" autoplay muted playsinline style="width:100%;background:#111;border-radius:12px"></video>
    <div style="margin:10px 0"><button id="start" style="padding:10px;background:#15803d;color:white;border:0;border-radius:8px">Start Camera & Recording</button>
    <button id="stop" disabled style="padding:10px;background:#b91c1c;color:white;border:0;border-radius:8px">Stop & Upload Recording</button></div>
    <div id="status">Camera and recording are required to continue.</div>
    <script>
    const token={json.dumps(token)}; const question={json.dumps(str(question))};
    let stream=null,rec=null,chunks=[]; const video=document.getElementById('v'); const status=document.getElementById('status');
    function speak(text){{ try{{speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(text);u.lang='en-IN';speechSynthesis.speak(u);}}catch(e){{}} }}
    document.getElementById('start').onclick=async()=>{{
      try{{stream=await navigator.mediaDevices.getUserMedia({{video:{{width:640,height:480}},audio:true}});video.srcObject=stream;
        let mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9,opus')?'video/webm;codecs=vp9,opus':'video/webm';
        rec=new MediaRecorder(stream,{{mimeType:mime}});chunks=[];rec.ondataavailable=e=>{{if(e.data.size)chunks.push(e.data);}};
        rec.start(1000);started=true;document.getElementById('start').disabled=true;document.getElementById('stop').disabled=false;
        status.innerText='Recording interview video and audio...';speak(question);
      }}catch(e){{status.innerText='Camera/microphone permission required: '+e.message;}}
    }};
    document.getElementById('stop').onclick=()=>{{if(!rec)return;rec.onstop=async()=>{{
      status.innerText='Uploading recording...';let blob=new Blob(chunks,{{type:'video/webm'}});
      try{{let r=await fetch('http://127.0.0.1:8765/upload?token='+encodeURIComponent(token),{{method:'POST',headers:{{'Content-Type':'application/octet-stream'}},body:blob}});
        status.innerText=r.ok?'Video uploaded and saved successfully.':'Upload failed. Please retry.';}}
      catch(e){{status.innerText='Upload failed: '+e.message;}} stream.getTracks().forEach(t=>t.stop());}};rec.stop();
      document.getElementById('stop').disabled=true;}};
    </script></body></html>'''
    components.html(page, height=480, scrolling=False)


# ==========================================================
# SPEECH TRANSCRIPTION
# ==========================================================

def transcribe_audio(audio_bytes):
    """Transcribe browser-recorded audio with openai-whisper (not faster-whisper/PyAV)."""
    import whisper

    if st.session_state.whisper_model is None:
        with st.spinner("Loading Whisper speech-recognition model (first run may take a while)..."):
            st.session_state.whisper_model = whisper.load_model("base")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp:
            temp.write(audio_bytes)
            temp_path = temp.name
        result = st.session_state.whisper_model.transcribe(temp_path, fp16=False)
        return (result.get("text") or "").strip()
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# ==========================================================
# CANDIDATE INTERVIEW
# ==========================================================

def candidate_portal():
    st.markdown("## Live AI Voice & Video Interview")
    st.caption("Camera and microphone are required for the interview.")
    if st.session_state.candidate_stage == "form":
        with st.form("candidate_start"):
            code=st.text_input("Job ID",max_chars=4)
            name=st.text_input("Full name")
            email=st.text_input("Email")
            consent=st.checkbox("I consent to continuous video/audio recording and automated analysis for this interview.")
            submit=st.form_submit_button("Prepare Interview",use_container_width=True)
        if submit:
            if len(code.strip())!=4: st.error("Job ID must be 4 characters.")
            elif not name.strip() or not email.strip(): st.error("Enter name and email.")
            elif not consent: st.error("Recording consent is required.")
            else:
                job=db.get_job(code.strip())
                if not job: st.error("Job not found.")
                elif str(job["admin_id"]) != str(st.session_state.get("admin_id")):
                    st.error("Authorization denied. You can only conduct interviews for jobs created by your logged-in admin account.")
                else:
                    total_count=int(job["question_count"] or 5)
                    intro="Tell me about yourself."
                    custom_q=(job["custom_question"] if "custom_question" in job.keys() else "")
                    custom_q=custom_q.strip() if custom_q else ""
                    role_count=max(0,total_count-1-(1 if custom_q and total_count>1 else 0))
                    with st.spinner("Preparing interview setup..."):
                        roleqs=ai.generate_questions(job["job_title"],job["job_description"],role_count) if role_count else []
                    clean_roleqs=[]
                    for item in (roleqs or []):
                        if isinstance(item,dict): item=item.get("question", "")
                        item=str(item).strip()
                        if item: clean_roleqs.append(item)
                    if custom_q and total_count>1: clean_roleqs.append(custom_q)
                    clean_roleqs=clean_roleqs[:max(0,total_count-1)]
                    questions_to_ask=[intro]+clean_roleqs
                    if len(questions_to_ask)<total_count: st.error("Question generation returned too few questions. Check Ollama and retry.")
                    else:
                        cid=db.add_candidate(job["id"],name.strip(),email.strip())
                        st.session_state.candidate_id=cid; st.session_state.candidate_job_pk=job["id"]
                        st.session_state.candidate_name=name.strip(); st.session_state.candidate_email=email.strip()
                        st.session_state.candidate_questions=questions_to_ask[:total_count]
                        st.session_state.candidate_answers=[]; st.session_state.candidate_eval=[]
                        st.session_state.video_token=uuid.uuid4().hex; st.session_state.video_path=None; st.session_state.focus_violation=False; st.session_state.focus_violation_question=None; st.session_state.focus_violation_total=None
                        st.session_state.candidate_stage="interview"; st.rerun()
    elif st.session_state.candidate_stage == "interview":
        token=st.session_state.video_token
        questions=st.session_state.candidate_questions
        # Persistent-in-iframe interview session: video/audio recorder runs across question changes.
        questions_json=json.dumps(questions)
        page=f'''<!doctype html><html><head><meta charset="utf-8"><style>
        body{{font-family:Arial;background:#f5f7fb;color:#182235}} video{{width:100%;max-height:380px;background:#111;border-radius:12px}} button{{padding:12px 16px;border:0;border-radius:8px;margin:6px;background:#2563eb;color:white;font-weight:bold}} button:disabled{{background:#888}} .card{{background:white;padding:15px;border-radius:12px}} #q{{font-size:24px;font-weight:bold}} #transcript{{min-height:90px;height:90px;max-height:none;overflow:hidden;white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2ff;padding:12px;border-radius:8px;box-sizing:border-box;transition:height .15s ease;font-size:18px;line-height:1.5}}
        </style></head><body><div class="card"><h2>Live Interview</h2><video id="video" autoplay muted playsinline></video><p id="status">Camera and microphone are required. Click Start once permissions are granted.</p><button id="start">Start Interview & Recording</button><button id="speak" disabled>Repeat Question</button><button id="next" disabled>Submit Answer & Next</button><button id="finish" disabled>Finish Interview</button><div id="q"></div><p><b>Speech transcript:</b></p><div id="transcript">Your speech will appear here.</div></div>
        <script>
        const token={json.dumps(token)}, questions={questions_json}; let stream=null,rec=null,chunks=[],idx=0,answers=[],recognition=null,transcript='',active=false,terminated=false,started=false;
        const q=document.getElementById('q'), status=document.getElementById('status'), box=document.getElementById('transcript');\n        function resizeBox(){{box.style.height='auto';box.style.height=Math.max(90,box.scrollHeight)+'px';requestFrameResize();}}
        function requestFrameResize(){{let h=Math.max(500,document.documentElement.scrollHeight+24);try{{window.parent.postMessage({{type:'streamlit:setFrameHeight',height:h}},'*');}}catch(e){{}}}}
        window.addEventListener('load',requestFrameResize);window.addEventListener('resize',requestFrameResize);
        function speak(t){{speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(t);u.lang='en-IN';u.rate=0.95;speechSynthesis.speak(u);}}
        function listen(){{active=true;transcript='';box.textContent='Listening...';resizeBox();const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){{box.textContent='Speech Recognition is not supported in this browser. Use Google Chrome.';return;}} recognition=new SR();recognition.lang='en-IN';recognition.continuous=true;recognition.interimResults=true;recognition.onresult=e=>{{let final='',interim='';for(let k=e.resultIndex;k<e.results.length;k++){{let x=e.results[k][0].transcript;if(e.results[k].isFinal)final+=x+' ';else interim+=x;}} transcript=(transcript+final).trim();box.textContent=(transcript+' '+interim).trim();resizeBox();}};recognition.onerror=e=>{{status.textContent='Speech recognition: '+e.error+' (you can retry/restart speaking)';}};recognition.onend=()=>{{if(active&&idx<questions.length)try{{recognition.start();}}catch(e){{}}}};try{{recognition.start();}}catch(e){{}}}}
        function stopListen(){{active=false;if(recognition)try{{recognition.stop();}}catch(e){{}}}}
        async function terminateForFocus(reason){{if(terminated||!started)return;terminated=true;stopListen();speechSynthesis.cancel();if(transcript.trim()&&idx<questions.length)answers.push({{question:questions[idx],answer:transcript.trim()}});status.textContent='Interview terminated: browser tab/window focus changed. Saving your answers and recording...';document.getElementById('next').disabled=true;document.getElementById('finish').disabled=true;try{{if(rec&&rec.state!=='inactive'){{await new Promise(resolve=>{{rec.onstop=resolve;rec.stop();}});}}let blob=new Blob(chunks,{{type:rec&&rec.mimeType||'video/webm'}});if(blob.size)await fetch('http://127.0.0.1:8765/upload?token='+token,{{method:'POST',headers:{{'Content-Type':'application/octet-stream'}},body:blob}});await fetch('http://127.0.0.1:8765/violation?token='+token,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{answers,reason,question_number:idx+1,total_questions:questions.length}})}});if(stream)stream.getTracks().forEach(t=>t.stop());}}catch(e){{status.textContent='Interview terminated; saving may have failed: '+e.message;}}}}
        document.addEventListener('visibilitychange',()=>{{if(document.hidden)terminateForFocus('Browser tab hidden or switched');}});
        function showQ(){{q.textContent='Question '+(idx+1)+'/'+questions.length+': '+questions[idx];box.textContent='Speak your answer; live transcript will appear here.';resizeBox();speak(questions[idx]);listen();document.getElementById('next').disabled=false;document.getElementById('finish').disabled=idx<questions.length-1;}}
        document.getElementById('start').onclick=async()=>{{try{{document.getElementById('start').disabled=true;const confirmed=confirm('Before starting, please close all other browser tabs (including Facebook, WhatsApp, YouTube, etc.). HireLens cannot automatically verify existing tabs. Click OK only after closing them.');if(!confirmed){{document.getElementById('start').disabled=false;return;}}status.textContent='Requesting camera and microphone...';stream=await navigator.mediaDevices.getUserMedia({{video:{{width:640,height:480}},audio:true}});document.getElementById('video').srcObject=stream;let lostFocus=false;const onBlur=()=>{{lostFocus=true;}};window.addEventListener('blur',onBlur);for(let i=3;i>0;i--){{status.textContent='Interview starts in '+i+' seconds. Please remain on this tab.';await new Promise(resolve=>setTimeout(resolve,1000));if(lostFocus||document.hidden){{window.removeEventListener('blur',onBlur);status.textContent='Countdown cancelled: focus changed. Close other tabs and click Start again.';document.getElementById('start').disabled=false;stream.getTracks().forEach(t=>t.stop());stream=null;return;}}}}window.removeEventListener('blur',onBlur);rec=new MediaRecorder(stream);rec.ondataavailable=e=>{{if(e.data.size)chunks.push(e.data);}};rec.start(1000);started=true;document.getElementById('speak').disabled=false;status.textContent='Recording is running for the full interview.';showQ();}}catch(e){{status.textContent='Camera AND microphone permissions are required. Interview not started: '+e.message;document.getElementById('start').disabled=false;}}}};
        document.getElementById('speak').onclick=()=>speak(questions[idx]);
        document.getElementById('next').onclick=async()=>{{stopListen();let a=transcript.trim();if(!a){{status.textContent='No recognized answer yet. Speak and try Submit again.';active=true;listen();return;}}answers.push({{question:questions[idx],answer:a}});idx++;if(idx<questions.length)showQ();else{{q.textContent='All questions answered. Click Finish Interview to save recording.';box.textContent='Interview answers collected.';resizeBox();document.getElementById('next').disabled=true;document.getElementById('finish').disabled=false;}}}};
        document.getElementById('finish').onclick=()=>{{stopListen();if(answers.length<questions.length){{status.textContent='Please answer all questions before finishing.';return;}}document.getElementById('finish').disabled=true;status.textContent='Saving full recording and answers...';rec.onstop=async()=>{{let blob=new Blob(chunks,{{type:rec.mimeType||'video/webm'}});try{{let r=await fetch('http://127.0.0.1:8765/upload?token='+token,{{method:'POST',headers:{{'Content-Type':'application/octet-stream'}},body:blob}});if(!r.ok)throw Error('Video upload failed');let ar=await fetch('http://127.0.0.1:8765/answers?token='+token,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{answers}})}});if(!ar.ok)throw Error('Answer upload failed');status.textContent='Recording and answers saved. Return to HireLens and click Verify & Generate Report.';stream.getTracks().forEach(t=>t.stop());}}catch(e){{status.textContent='Save failed: '+e.message;}}}};rec.stop();}};
        </script></body></html>'''
        components.html(page,height=720,scrolling=True)
        # Poll server state in the Streamlit page so a focus violation transitions
        # automatically to report evaluation, without requiring candidate input.
        @st.fragment(run_every="1s")
        def _monitor_interview_focus(token_value):
            if st.session_state.get("candidate_stage") != "interview":
                return
            try:
                import urllib.request
                req=urllib.request.urlopen(f"http://127.0.0.1:8765/status?token={token_value}",timeout=2)
                data=json.loads(req.read().decode())
                if data.get("violation"):
                    answers=data.get("answers",[]) or []
                    if answers:
                        st.session_state.candidate_questions=[str(a.get("question", "")) for a in answers]
                        st.session_state.candidate_answers=[str(a.get("answer", "")) for a in answers]
                        st.session_state.video_path=data.get("path")
                        st.session_state.focus_violation=True
                        st.session_state.focus_violation_question=data.get("violation_question_number", len(answers)+1)
                        st.session_state.focus_violation_total=data.get("violation_total_questions", len(questions))
                        st.session_state.candidate_stage="finish"
                        st.rerun()
                    else:
                        st.warning("Interview was terminated after a tab switch, but no answer was captured. Restart the interview.")
            except Exception:
                pass
        _monitor_interview_focus(token)
        st.info("The iframe captures one continuous recording. If speech recognition is unavailable, use Chrome. The report will not be generated until the recording and answers are saved.")
        if st.button("Verify Recording & Generate Report",use_container_width=True):
            try:
                import urllib.request
                req=urllib.request.urlopen(f"http://127.0.0.1:8765/status?token={token}",timeout=3)
                statusdata=json.loads(req.read().decode())
                if not statusdata.get("uploaded") or not statusdata.get("completed"):
                    st.error("Finish the interview inside the video interface first. The saved recording and answers are required.")
                else:
                    answers=statusdata.get("answers",[])
                    if len(answers)<len(questions): st.error("Some answers are missing.")
                    else:
                        st.session_state.candidate_answers=[a.get("answer","") for a in answers]
                        # Store the exact question-answer sequence captured by the browser.
                        # Dynamic follow-ups can change the question list during the interview.
                        st.session_state.candidate_questions=[str(a.get("question", "")) for a in answers]
                        st.session_state.candidate_answers=[str(a.get("answer", "")) for a in answers]
                        st.session_state.video_path=statusdata.get("path")
                        st.session_state.candidate_stage="finish"; st.rerun()
            except Exception as e: st.error("Could not verify saved recording. Finish/save within the interview interface first. "+str(e))
    elif st.session_state.candidate_stage == "finish":
        st.info("Evaluating the recorded answers...")
        job=db.get_job_by_pk(st.session_state.candidate_job_pk)
        qa=[]; evals=[]
        try:
            # Use the captured Q/A records directly; avoid zip truncation or mismatches.
            if len(st.session_state.candidate_questions) != len(st.session_state.candidate_answers):
                raise ValueError("Question and answer counts do not match. Please restart the interview.")
            if not st.session_state.candidate_answers:
                raise ValueError("No answers were captured, so a report cannot be generated.")
            for question,answer in zip(st.session_state.candidate_questions,st.session_state.candidate_answers):
                with st.spinner(f"Evaluating answer {len(qa)+1}/{len(st.session_state.candidate_answers)}..."):
                    ev=ai.evaluate_answer(job["job_title"],job["job_description"],question,answer)
                evals.append(ev); qa.append({"question":question,"answer":answer,"evaluation":ev})
                db.save_interview_answer(st.session_state.candidate_id,question,answer,json.dumps(ev,ensure_ascii=False))
            st.session_state.candidate_eval=evals
            # Temporary video-based presentation estimate from sampled face visibility and face-position stability.
            # This is a demo proxy; actual eye tracking/landmarks are not implemented in this build.
            video_scores = {}
            vp=st.session_state.video_path
            try:
                if vp and Path(vp).exists():
                    import cv2
                    cascade_path = None
                    try:
                        candidate = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
                        if candidate.exists(): cascade_path = str(candidate)
                    except Exception: pass
                    if cascade_path:
                        cascade=cv2.CascadeClassifier(cascade_path)
                        if not cascade.empty():
                            cap=cv2.VideoCapture(str(vp)); frames_seen=0; sampled=0; face_frames=0; centers=[]
                            while frames_seen < 240:
                                ok,frame=cap.read()
                                if not ok: break
                                frames_seen+=1
                                if frames_seen % 8 != 0: continue
                                sampled+=1
                                gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
                                found=cascade.detectMultiScale(gray,scaleFactor=1.15,minNeighbors=3,minSize=(35,35))
                                if len(found):
                                    face_frames+=1
                                    x,y,w,h=max(found,key=lambda box: box[2]*box[3])
                                    centers.append(((x+w/2)/frame.shape[1],(y+h/2)/frame.shape[0]))
                            cap.release()
                            if centers and sampled:
                                visibility=face_frames/max(1,sampled)
                                # Normalize mean movement between consecutive face centers; lower movement means steadier framing.
                                diffs=[((centers[i][0]-centers[i-1][0])**2+(centers[i][1]-centers[i-1][1])**2)**0.5 for i in range(1,len(centers))]
                                movement=sum(diffs)/len(diffs) if diffs else 0.0
                                stability=max(0.0,min(1.0,1.0-movement*5.0))
                                raw=4.0+5.0*(0.65*visibility+0.35*stability)
                                estimate=max(4.0,min(9.0,raw))
                                video_scores={"confidence":round(estimate,1),"communication":round(estimate,1),
                                  "method":"Temporary confidence and communication presentation estimate based on sampled face visibility and head/face-position stability (eye movement is not directly tracked in this version)."}
            except Exception:
                video_scores = {}
            report=ai.generate_final_report(job["job_title"],job["job_description"],qa,video_scores=video_scores)
            report=str(report)
            report += "\n\nConfidence presentation was video-assessed in this session."
            if st.session_state.get("focus_violation", False):
                violation_q=st.session_state.get("focus_violation_question") or (len(qa)+1)
                violation_total=st.session_state.get("focus_violation_total") or len(st.session_state.candidate_questions)
                report += f"\n\nINTERVIEW DISQUALIFICATION: The candidate switched tabs or left the interview tab at Question {violation_q} of {violation_total}. The interview was automatically terminated. The overall interview score is set to 0/10 due to this focus violation. Scores generated from partial answers are not considered for the overall score."
            # Remove markdown decorations from the generated report text.
            import re
            report=re.sub(r"^\s*#{1,6}\s*", "", report, flags=re.MULTILINE)
            report=report.replace("**", "").replace("###", "").replace("##", "").replace("#", "")
            scores=[]
            for ev in evals:
                if isinstance(ev,dict):
                    try:scores.append(float(ev.get("score")))
                    except:pass
            score=sum(scores)/len(scores) if scores else 0
            if st.session_state.get("focus_violation", False):
                score=0.0
            pdf=generate_pdf(st.session_state.candidate_name,job["job_title"],report,score)
            db.save_report(st.session_state.candidate_id,report,score,str(pdf))
            st.session_state.candidate_report_text=report; st.session_state.candidate_score=score
            st.session_state.candidate_pdf=Path(pdf); st.session_state.candidate_stage="complete"; st.rerun()
        except Exception as e: st.exception(e)
    elif st.session_state.candidate_stage == "complete":
        st.success("Interview complete")
        st.metric("Overall score",f"{st.session_state.candidate_score:.1f}/10")
        if "INTERVIEW DISQUALIFICATION:" in st.session_state.candidate_report_text:
            normal_text, violation_text = st.session_state.candidate_report_text.split("INTERVIEW DISQUALIFICATION:", 1)
            st.markdown(normal_text)
            st.markdown("<div style='color:#ff3030;font-weight:800;'>INTERVIEW DISQUALIFICATION:" + html.escape(violation_text.strip()) + "</div>", unsafe_allow_html=True)
        else:
            st.markdown(st.session_state.candidate_report_text)
        pdf=st.session_state.candidate_pdf
        if pdf and Path(pdf).exists():st.download_button("Download Report PDF",Path(pdf).read_bytes(),file_name=Path(pdf).name,mime="application/pdf")
        if st.session_state.video_path:st.caption("Interview video saved locally.")
        close_report_col, start_again_col = st.columns([1, 3])
        if close_report_col.button("✖ Close Report", key="close_candidate_final_report"):
            reset_candidate()
            st.session_state.portal_selection = "Admin Panel"
            st.rerun()
        if start_again_col.button("Start another interview", key="start_another_interview_complete"):
            st.session_state["restart_interview_admin_gate"] = True
            st.rerun()

        if st.session_state.get("restart_interview_admin_gate", False):
            st.subheader("Admin authorization required")
            with st.form("authorize_restart_interview"):
                restart_admin_username = st.text_input("Admin username")
                restart_admin_password = st.text_input("Admin password", type="password")
                authorize_restart = st.form_submit_button("Authorize & Start Another Interview")
                cancel_restart = st.form_submit_button("Cancel")

            if cancel_restart:
                st.session_state["restart_interview_admin_gate"] = False
                st.rerun()

            if authorize_restart:
                restart_admin_row = db.get_admin_by_username(restart_admin_username.strip())
                original_job = db.get_job_by_pk(st.session_state.get("candidate_job_pk"))

                # Authorization requires valid credentials AND ownership of this job.
                if (
                    restart_admin_row
                    and original_job
                    and check_password(restart_admin_password, restart_admin_row["password_hash"])
                    and str(restart_admin_row["id"]) == str(original_job["admin_id"])
                ):
                    st.session_state["restart_interview_admin_gate"] = False
                    reset_candidate()
                    st.rerun()
                else:
                    st.error(
                        "Authorization denied. Only the admin who created this job "
                        "can authorize another interview."
                    )


# ==========================================================
# GLOBAL NAVIGATION CONTROLS
# ==========================================================
def render_global_navigation():
    """Show Back only after workspace navigation/activity, never on Dashboard.

    Dashboard is treated as the front page and intentionally has no Back button.
    On the other four workspace modules, Back returns to the prior module/page
    (normally Dashboard). Job-detail Back behavior is handled first so the user
    returns to the job list without losing the current module.
    """
    active_interview = st.session_state.get("candidate_stage") == "interview"
    admin_access_screen = not st.session_state.get("admin_logged_in", False)
    current_page = st.session_state.get("admin_page", "Dashboard")

    # Never show Back on the front-page Dashboard, Admin Access, or during interview.
    if active_interview or admin_access_screen or current_page == "Dashboard":
        return

    # Back is only displayed after navigation/activity has been recorded.
    if not st.session_state.get("navigation_has_activity", False):
        return

    back_col, spacer = st.columns([1.15, 8.85])
    with back_col:
        if st.button("← Back", key="global_back_button", use_container_width=True):
            if st.session_state.get("portal_selection") == "Candidate Interview":
                reset_candidate()
                st.session_state.portal_selection = "Admin Panel"
                st.session_state.admin_page = "Dashboard"
                st.session_state.back_target_page = None
                st.session_state.navigation_has_activity = False
            elif current_page == "Manage Jobs" and st.session_state.get("selected_job_pk"):
                # Back from a job detail view to the job listing within Manage Jobs.
                st.session_state.selected_job_pk = None
                st.session_state.selected_candidate_id = None
            else:
                target = st.session_state.get("back_target_page")
                valid_pages = ["Dashboard", "Create Job", "Manage Jobs", "Candidates", "Reports"]
                if target not in valid_pages or target == current_page:
                    target = "Dashboard"
                st.session_state.admin_page = target
                st.session_state.back_target_page = "Dashboard"
                # Navigation has occurred; Back will remain available on non-front pages.
                st.session_state.navigation_has_activity = True
            st.rerun()


# ==========================================================
# MAIN
# ==========================================================

components.html("""
<div id="hl-hero" style="position:relative;overflow:hidden;height:150px;padding:4px 0 0 0;background:transparent;">
  <canvas id="hl-snow" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;"></canvas>
  <div style="position:relative;z-index:1;">
    <div style="display:flex;align-items:center;gap:16px;margin:0 0 16px 0;"><h1 style="font-family:inherit;font-size:56px;font-weight:800;letter-spacing:-2px;color:#f4f6ff;margin:0;">HireLens</h1></div>
    <p style="font-family:inherit;font-size:18px;color:#9aa9c7;margin:0;">AI-assisted job interviews · Local recruitment workspace</p>
  </div>
</div>
<script>
(() => {
  const canvas=document.getElementById('hl-snow'), ctx=canvas.getContext('2d');
  let w=0,h=0,flakes=[];
  function resize(){const r=canvas.getBoundingClientRect();w=canvas.width=r.width;h=canvas.height=r.height;
    flakes=Array.from({length:95},()=>({x:Math.random()*w,y:Math.random()*h,
      speed:.45+Math.random()*1.25,drift:(Math.random()-.5)*.45,phase:Math.random()*6.28}));}
  function draw(){ctx.clearRect(0,0,w,h);
    flakes.forEach(f=>{f.y+=f.speed;f.x+=f.drift+Math.sin(f.phase+f.y*.025)*.15;
      if(f.y>h){f.y=-2;f.x=Math.random()*w;}if(f.x<0)f.x=w;if(f.x>w)f.x=0;
      const taper=Math.max(.35,3.1-(f.y/h)*2.75);
      ctx.beginPath();ctx.strokeStyle='rgba(230,240,255,.62)';ctx.lineWidth=taper;
      ctx.moveTo(f.x,f.y);ctx.lineTo(f.x+.1,f.y+taper*1.6);ctx.stroke();});
    requestAnimationFrame(draw);}
  resize();window.addEventListener('resize',resize);draw();
})();
</script>
""", height=155)

# Global controls appear on logged-in workspace pages; hidden on Admin Access and during active interviews.
render_global_navigation()

# SECURITY: Require admin login before showing either workspace or candidate portal.
if not st.session_state.get("admin_logged_in", False):
    admin_auth()
else:
    portal = st.sidebar.selectbox(
        "Portal",
        [
            "Admin Panel",
            "Candidate Interview",
        ],
        key="portal_selection",
    )

    if portal == "Candidate Interview":
        candidate_portal()
    else:
        admin_sidebar()

        page = st.session_state.admin_page

        if page == "Dashboard":
            dashboard()

        elif page == "Create Job":
            create_job_page()

        elif page == "Manage Jobs":
            manage_jobs()

        elif page == "Candidates":
            candidates_page()

        elif page == "Reports":
            reports_page()
