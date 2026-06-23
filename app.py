"""
app.py — Overhauled Streamlit Web Interface
AI-Powered Financial Analyst RAG System

Features:
  - "Anti-Gravity" Design System: Deep navy backgrounds, frosted glass (glassmorphism),
    cyan active accents, mint green success tags, terracotta action buttons.
  - Persistent Frosted-Glass Top Navigation Bar (completely removing left sidebar).
  - Dedicated query-based routing (/?page=login, /?page=signup, /?page=logout).
  - SQLite + bcrypt backend password verification and secure session token management.
  - Dashboard column layout: Left (Tab 1: Chat, Tab 2: Result Sheet), Right (Documents, API & Status).
"""

import os
import sys
import time
import threading
import shutil
import tempfile
import textwrap
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize directories & paths
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Add project root to sys path
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st
import streamlit.components.v1 as components
import user_db

# ---------------------------------------------------------------------------
# Page config — MUST be the first Streamlit command called
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="FinAnalyst AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Initialize user database
user_db.init_db()

# ---------------------------------------------------------------------------
# Session and Cookie Authentication Gate
# ---------------------------------------------------------------------------
cookie_token = st.context.cookies.get("session_token")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "auth_user" not in st.session_state:
    st.session_state.auth_user = ""
if "auth_error" not in st.session_state:
    st.session_state.auth_error = ""

# Auto-login if valid session cookie exists
if not st.session_state.authenticated and cookie_token:
    verified_email = user_db.verify_session(cookie_token)
    if verified_email:
        st.session_state.authenticated = True
        st.session_state.auth_user = verified_email

# ---------------------------------------------------------------------------
# Routing via Query Parameters
# ---------------------------------------------------------------------------
current_page = st.query_params.get("page", "dashboard")

# Logout logic
if current_page == "logout":
    if cookie_token:
        user_db.delete_session(cookie_token)
    st.session_state.authenticated = False
    st.session_state.auth_user = ""
    st.query_params["page"] = "login"
    components.html("""
    <script>
    parent.document.cookie = "session_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 UTC; SameSite=Strict";
    parent.window.location.href = "/?page=login";
    </script>
    """, height=0)
    st.stop()

# Force Login/Signup query parameters if unauthenticated
if not st.session_state.authenticated:
    if current_page not in ["login", "signup"]:
        st.query_params["page"] = "login"
        st.rerun()
else:
    # If authenticated, prevent accessing login/signup routes
    if current_page in ["login", "signup"]:
        st.query_params["page"] = "dashboard"
        st.rerun()

# ---------------------------------------------------------------------------
# Premium "Anti-Gravity" CSS Design System
# ---------------------------------------------------------------------------
st.markdown(textwrap.dedent("""
<style>
/* ── Google Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Global Styles & High Contrast Text Rules ── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
    background-color: #050814 !important;
    color: #E2E8F0 !important;
}

/* Enforce light text color in main area */
.stApp p, .stApp li, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
    color: #E2E8F0 !important;
}

/* ── App Background ── */
.stApp {
    background: #050814 !important;
    min-height: 100vh;
}

/* Background space-glow effect */
.stApp::before {
    content: '';
    position: absolute;
    width: 600px;
    height: 600px;
    background: radial-gradient(circle, rgba(0, 240, 255, 0.05) 0%, rgba(224, 90, 71, 0.01) 50%, transparent 100%);
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    filter: blur(80px);
    z-index: 0;
    pointer-events: none;
}

/* Hide Streamlit Sidebar completely */
[data-testid="stSidebar"] {
    display: none !important;
}

/* ── Main content area spacing ── */
.main .block-container {
    padding: 7rem 2rem 2rem 2rem !important; /* Leave space for top nav bar */
    max-width: 1200px;
    margin: 0 auto;
}

/* ── Top Navigation Bar ── */
.top-nav {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    height: 70px;
    background: rgba(10, 16, 32, 0.65) !important;
    backdrop-filter: blur(16px) saturate(180%);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 3rem;
    z-index: 9999;
    box-shadow: 0 4px 30px rgba(0, 0, 0, 0.3);
}

.nav-brand {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    text-decoration: none;
}
.nav-brand-logo {
    font-size: 1.6rem;
}
.nav-brand-name {
    font-size: 1.25rem;
    font-weight: 700;
    color: #FFFFFF !important;
    letter-spacing: -0.3px;
}

/* Center menu dropdowns */
.nav-menu {
    display: flex;
    align-items: center;
}
.nav-item-dropdown {
    position: relative;
    margin: 0 0.8rem;
}
.dropdown-trigger {
    color: #94A3B8 !important;
    text-decoration: none;
    font-size: 0.92rem;
    font-weight: 500;
    padding: 0.5rem 1rem;
    border-radius: 8px;
    transition: all 0.2s ease;
    cursor: pointer;
    user-select: none;
}
.dropdown-trigger:hover, .nav-item-dropdown:hover .dropdown-trigger {
    background: rgba(255, 255, 255, 0.05);
    color: #00F0FF !important;
}
.dropdown-content {
    display: none;
    position: absolute;
    top: 100%;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(8, 12, 26, 0.95);
    backdrop-filter: blur(20px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
    min-width: 250px;
    padding: 0.75rem;
    z-index: 10000;
    margin-top: 0.6rem;
}
.nav-item-dropdown:hover .dropdown-content {
    display: block;
}
.dropdown-item {
    color: #94A3B8 !important;
    text-decoration: none;
    display: block;
    padding: 0.6rem 0.8rem;
    font-size: 0.85rem;
    border-radius: 6px;
    transition: all 0.2s ease;
}
.dropdown-item:hover {
    background: rgba(0, 240, 255, 0.08);
    color: #00F0FF !important;
}
.dropdown-item strong {
    color: #00FFC2 !important;
}

/* Right user controls */
.nav-controls {
    display: flex;
    align-items: center;
    gap: 1rem;
}
.nav-btn {
    padding: 0.5rem 1.2rem;
    border-radius: 8px;
    font-size: 0.88rem;
    font-weight: 600;
    text-decoration: none;
    transition: all 0.2s ease;
    display: inline-block;
    text-align: center;
}
.nav-btn-terracotta {
    background: #D35D4A !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 10px rgba(211, 93, 74, 0.3);
}
.nav-btn-terracotta:hover {
    background: #C24F3D !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(211, 93, 74, 0.4);
}
.nav-btn-outline {
    background: transparent;
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #E2E8F0 !important;
}
.nav-btn-outline:hover {
    background: rgba(255, 255, 255, 0.05);
    border-color: #00F0FF;
    color: #00F0FF !important;
}
.nav-link {
    color: #94A3B8 !important;
    text-decoration: none;
    font-size: 0.9rem;
    font-weight: 500;
    transition: all 0.2s ease;
}
.nav-link:hover {
    color: #00F0FF !important;
}
.user-avatar {
    width: 32px;
    height: 32px;
    background: rgba(0, 240, 255, 0.12);
    border: 1.5px solid #00F0FF;
    color: #00F0FF !important;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.85rem;
}

/* Center the auth form container */
.auth-container {
    max-width: 420px;
    margin: 4vh auto;
    background: rgba(16, 24, 48, 0.45) !important;
    backdrop-filter: blur(12px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 20px;
    padding: 2.5rem;
    box-shadow: 0 15px 35px rgba(0, 0, 0, 0.4), 0 0 50px rgba(0, 240, 255, 0.03);
}

/* Input fields style inside auth */
.auth-container [data-testid="stTextInput"] input {
    background-color: rgba(10, 15, 30, 0.6) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 8px !important;
    color: #E2E8F0 !important;
    padding: 10px 14px !important;
    font-size: 0.95rem !important;
    transition: all 0.25s ease !important;
}
.auth-container [data-testid="stTextInput"] input:focus {
    border-color: #00F0FF !important;
    box-shadow: 0 0 0 3px rgba(0, 240, 255, 0.2) !important;
    background-color: rgba(10, 15, 30, 0.8) !important;
}

/* Input labels in auth */
.auth-container [data-testid="stTextInput"] label p {
    color: #94A3B8 !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
}

/* Buttons style in auth */
.auth-container button {
    width: 100% !important;
    background-color: #D35D4A !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    height: 46px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.3px !important;
    box-shadow: 0 4px 10px rgba(211, 93, 74, 0.3) !important;
    transition: all 0.2s ease !important;
}
.auth-container button:hover {
    background-color: #C24F3D !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 14px rgba(211, 93, 74, 0.4) !important;
}
.auth-container button:active {
    transform: translateY(0px) !important;
}
.auth-container button p {
    color: #FFFFFF !important;
}

/* Hide streamlit form borders inside auth */
.auth-container [data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}

/* ── Frosted Glass Cards (Controls) ── */
.glass-card {
    background: rgba(16, 24, 48, 0.35) !important;
    backdrop-filter: blur(10px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.06) !important;
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
}
.glass-card h4 {
    color: #00F0FF !important;
    margin-top: 0 !important;
    margin-bottom: 0.75rem !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.3px;
}

/* ── Page Header ── */
.page-header {
    background: rgba(16, 24, 48, 0.35);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}
.page-header h1 {
    font-size: 2rem;
    font-weight: 700;
    color: #FFFFFF !important;
    margin: 0 0 0.4rem 0;
    letter-spacing: -0.5px;
}
.page-header p {
    color: #94A3B8 !important;
    font-size: 0.95rem;
    margin: 0;
    font-weight: 400;
}

/* ── Tab Styling ── */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: rgba(16, 24, 48, 0.45) !important;
    backdrop-filter: blur(8px);
    border-radius: 12px !important;
    padding: 4px !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    gap: 2px !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    border-radius: 8px !important;
    color: #94A3B8 !important;
    font-weight: 500 !important;
    font-size: 0.9rem !important;
    padding: 0.5rem 1.5rem !important;
    transition: all 0.2s ease !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    background: rgba(0, 240, 255, 0.08) !important;
    color: #00F0FF !important;
    border: 1px solid rgba(0, 240, 255, 0.16) !important;
}
[data-testid="stTabs"] [aria-selected="true"] span {
    color: #00F0FF !important;
}

/* ── Chat messages ── */
[data-testid="stChatMessage"] {
    background: rgba(16, 24, 48, 0.45) !important;
    backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    margin: 0.5rem 0 !important;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}
[data-testid="stChatMessage"][data-testid*="user"] {
    border-left: 3px solid #D35D4A !important;
}
[data-testid="stChatMessage"][data-testid*="assistant"] {
    border-left: 3px solid #00F0FF !important;
}

/* Force readable text inside chat messages */
[data-testid="stChatMessage"] *,
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] li {
    color: #E2E8F0 !important;
}

/* Style inline code inside chat messages */
[data-testid="stChatMessage"] code {
    background-color: rgba(10, 15, 30, 0.8) !important;
    color: #00F0FF !important;
    padding: 0.2rem 0.4rem !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.9em !important;
}

/* ── Chat input ── */
[data-testid="stChatInput"] {
    background: rgba(16, 24, 48, 0.6) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 12px !important;
}
[data-testid="stChatInput"] textarea {
    color: #E2E8F0 !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #00F0FF !important;
    box-shadow: 0 0 10px rgba(0, 240, 255, 0.3) !important;
}

/* ── Buttons ── */
.stButton > button {
    background: #D35D4A !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1.4rem !important;
    transition: all 0.25s ease !important;
    box-shadow: 0 4px 10px rgba(211, 93, 74, 0.3) !important;
    letter-spacing: 0.2px !important;
}
.stButton > button:hover {
    background: #C24F3D !important;
    box-shadow: 0 6px 14px rgba(211, 93, 74, 0.4) !important;
    transform: translateY(-1px) !important;
}
.stButton > button * {
    color: #ffffff !important;
}

/* ── Download button ── */
.stDownloadButton > button {
    background: transparent !important;
    color: #00F0FF !important;
    border: 1px solid #00F0FF !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.25s ease !important;
}
.stDownloadButton > button:hover {
    background: rgba(0, 240, 255, 0.08) !important;
    transform: translateY(-1px) !important;
}
.stDownloadButton > button * {
    color: #00F0FF !important;
}

/* ── Text inputs ── */
.stTextInput > div > div > input {
    background: rgba(16, 24, 48, 0.45) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 10px !important;
    color: #E2E8F0 !important;
    font-family: 'Inter', sans-serif !important;
    padding: 0.6rem 1rem !important;
}
.stTextInput > div > div > input:focus {
    border-color: #00F0FF !important;
    box-shadow: 0 0 10px rgba(0, 240, 255, 0.3) !important;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: rgba(16, 24, 48, 0.3) !important;
    border: 2px dashed rgba(0, 240, 255, 0.2) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    transition: all 0.2s ease !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: #00F0FF !important;
    background: rgba(0, 240, 255, 0.04) !important;
}
[data-testid="stFileUploader"] * {
    color: #94A3B8 !important;
}

/* ── Status / info cards ── */
.stat-card {
    background: rgba(16, 24, 48, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 0.9rem 1.1rem;
    margin: 0.4rem 0;
    display: flex;
    align-items: center;
    gap: 0.7rem;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
}
.stat-card .stat-icon { font-size: 1.2rem; }
.stat-card .stat-text { font-size: 0.85rem; color: #94A3B8 !important; }
.stat-card .stat-value { font-size: 0.95rem; color: #FFFFFF !important; font-weight: 600; }

/* ── Report container ── */
.report-container {
    background: rgba(16, 24, 48, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    padding: 2rem;
    margin-top: 1.5rem;
    line-height: 1.7;
    color: #E2E8F0 !important;
}
.report-container * {
    color: #E2E8F0 !important;
}
.report-container h2, .report-container h1, .report-container h3, .report-container h4 {
    color: #00F0FF !important;
    border-bottom: 1px solid rgba(0, 240, 255, 0.2) !important;
    padding-bottom: 0.5rem !important;
}
.report-container table {
    border-collapse: collapse !important;
    width: 100% !important;
    margin: 1rem 0 !important;
}
.report-container th {
    background-color: rgba(16, 24, 48, 0.8) !important;
    color: #00F0FF !important;
    font-weight: 600 !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    padding: 8px 12px !important;
    text-align: left !important;
}
.report-container td {
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    padding: 8px 12px !important;
    color: #94A3B8 !important;
}

/* ── Expander ── */
[data-testid="stExpander"] {
    background: rgba(16, 24, 48, 0.45) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 10px !important;
}
[data-testid="stExpander"] * {
    color: #E2E8F0 !important;
}

/* ── Info / success / error boxes ── */
div[data-testid="stAlert"] {
    background-color: rgba(16, 24, 48, 0.45) !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 10px !important;
}
div[data-testid="stAlert"] p {
    color: #E2E8F0 !important;
}

/* ── Captions ── */
.stCaption, .stCaption *, [data-testid="stCaptionContainer"] {
    color: #94A3B8 !important;
}

/* ── Spinner ── */
.stSpinner > div { border-top-color: #00F0FF !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #050814; }
::-webkit-scrollbar-thumb { background: rgba(0, 240, 255, 0.15); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(0, 240, 255, 0.25); }
</style>
"""), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# LOGIN AND SIGNUP SCREEN RENDERING
# ---------------------------------------------------------------------------
if not st.session_state.authenticated:
    # Fullscreen configuration for Auth Screens
    st.markdown(textwrap.dedent("""
    <style>
    #MainMenu, header, footer,
    [data-testid="stToolbar"],
    [data-testid="stSidebar"],
    [data-testid="stStatusWidget"]        { display: none !important; }
    .main .block-container {
        padding: 0 !important;
        max-width: 420px !important;
        margin: 10vh auto !important;
        position: relative;
        z-index: 10;
    }
    .stApp {
        background: #050814 !important;
    }
    
    /* Background space-glow effect centered on screen */
    .stApp::before {
        content: '';
        position: absolute;
        width: 800px;
        height: 800px;
        background: radial-gradient(circle, rgba(0, 240, 255, 0.15) 0%, rgba(224, 90, 71, 0.05) 45%, transparent 75%);
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        filter: blur(100px);
        z-index: 0;
        pointer-events: none;
    }
    </style>
    """), unsafe_allow_html=True)

    # Brand header
    st.markdown(textwrap.dedent("""
    <div style="text-align: center; margin-bottom: 2rem; position: relative; z-index: 10;">
        <div style="font-size: 3rem; margin-bottom: 0.5rem;">📊</div>
        <div style="font-size: 1.6rem; font-weight: 700; color: #FFFFFF !important; letter-spacing: -0.5px;">FinAnalyst AI</div>
        <div style="font-size: 0.9rem; color: #94A3B8 !important;">RAG-Powered Financial Intelligence</div>
    </div>
    """), unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="auth-container">', unsafe_allow_html=True)
        
        if current_page == "login":
            st.markdown('<h3 style="text-align:center; color:#FFFFFF !important; margin-bottom:1.5rem; font-weight:600;">Sign In</h3>', unsafe_allow_html=True)
            if st.session_state.auth_error:
                st.error(st.session_state.auth_error)
                
            with st.form("login_form", clear_on_submit=False):
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Sign In")
                
                if submitted:
                    if not email or "@" not in email or "." not in email:
                        st.session_state.auth_error = "Please enter a valid email address."
                        st.rerun()
                    elif len(password) < 6:
                        st.session_state.auth_error = "Password must be at least 6 characters."
                        st.rerun()
                    else:
                        success, msg, user_info = user_db.verify_user(email, password)
                        if success:
                            token = user_db.create_session(email)
                            st.session_state.authenticated = True
                            st.session_state.auth_user = email
                            st.session_state.auth_error = ""
                            components.html(f"""
                            <script>
                            parent.document.cookie = "session_token={token}; path=/; max-age=604800; SameSite=Strict";
                            parent.window.location.href = "/?page=dashboard";
                            </script>
                            """, height=0)
                            st.rerun()
                        else:
                            st.session_state.auth_error = msg
                            st.rerun()
                            
            st.markdown('<div style="text-align:center; margin-top:1.5rem;"><span style="color:#94A3B8 !important; font-size:0.88rem;">Don\'t have an account? </span><a href="/?page=signup" target="_parent" style="color:#00F0FF !important; font-weight:600; text-decoration:none; font-size:0.88rem;">Create one</a></div>', unsafe_allow_html=True)
            
        else: # signup
            st.markdown('<h3 style="text-align:center; color:#FFFFFF !important; margin-bottom:1.5rem; font-weight:600;">Create Account</h3>', unsafe_allow_html=True)
            if st.session_state.auth_error:
                st.error(st.session_state.auth_error)
                
            with st.form("signup_form", clear_on_submit=False):
                col_fn, col_ln = st.columns(2)
                with col_fn:
                    fname = st.text_input("First name", placeholder="John")
                with col_ln:
                    lname = st.text_input("Last name", placeholder="Doe")
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                confirm = st.text_input("Confirm password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Create Account")
                
                if submitted:
                    if not fname.strip() or not lname.strip():
                        st.session_state.auth_error = "First and last name are required."
                        st.rerun()
                    elif not email or "@" not in email or "." not in email:
                        st.session_state.auth_error = "Please enter a valid email address."
                        st.rerun()
                    elif len(password) < 6:
                        st.session_state.auth_error = "Password must be at least 6 characters."
                        st.rerun()
                    elif password != confirm:
                        st.session_state.auth_error = "Passwords do not match."
                        st.rerun()
                    else:
                        success, msg = user_db.create_user(email, password, fname, lname)
                        if success:
                            success_ver, msg_ver, user_info = user_db.verify_user(email, password)
                            if success_ver:
                                token = user_db.create_session(email)
                                st.session_state.authenticated = True
                                st.session_state.auth_user = email
                                st.session_state.auth_error = ""
                                components.html(f"""
                                <script>
                                parent.document.cookie = "session_token={token}; path=/; max-age=604800; SameSite=Strict";
                                parent.window.location.href = "/?page=dashboard";
                                </script>
                                """, height=0)
                                st.rerun()
                        else:
                            st.session_state.auth_error = msg
                            st.rerun()
                            
            st.markdown('<div style="text-align:center; margin-top:1.5rem;"><span style="color:#94A3B8 !important; font-size:0.88rem;">Already have an account? </span><a href="/?page=login" target="_parent" style="color:#00F0FF !important; font-weight:600; text-decoration:none; font-size:0.88rem;">Sign in</a></div>', unsafe_allow_html=True)
            
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()


# ---------------------------------------------------------------------------
# ── BELOW THIS LINE: Only reached when authenticated ──────────────────────
# ---------------------------------------------------------------------------

# Lazy-import agent functions
@st.cache_resource(show_spinner=False)
def load_agent():
    """Import and return the agent functions. Cached so it only runs once."""
    try:
        from agent import ask_question, generate_result_sheet
        return ask_question, generate_result_sheet, None
    except Exception as e:
        return None, None, str(e)


# Background ingestion worker
def _run_ingestion_pipeline():
    """Run ingest.py then vector_store.py in-process."""
    try:
        from ingest import run_ingestion_pipeline
        from vector_store import create_vector_db
        run_ingestion_pipeline()
        create_vector_db(force_rebuild=True)
        return True, "Database updated successfully."
    except Exception as exc:
        return False, str(exc)


# Session state initialisation
def _init_state():
    defaults = {
        "messages":           [],
        "ingestion_status":   None,   # None | "running" | "done" | "error"
        "ingestion_message":  "",
        "report_content":     "",
        "report_company":     "",
        "db_chunk_count":     None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    if "ingested_files" not in st.session_state:
        existing = []
        if os.path.exists(DATA_DIR):
            try:
                existing = [f for f in os.listdir(DATA_DIR) if f.lower().endswith(".pdf")]
            except Exception:
                pass
        st.session_state.ingested_files = existing

_init_state()


# Helper: get chunk count from ChromaDB
def _get_db_count() -> int:
    try:
        import chromadb
        from vector_store import CHROMA_DB_DIR, COLLECTION_NAME
        client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        col = client.get_or_create_collection(COLLECTION_NAME)
        return col.count()
    except Exception:
        return 0


# Load database counts
if st.session_state.db_chunk_count is None:
    st.session_state.db_chunk_count = _get_db_count()

chunk_count = st.session_state.db_chunk_count


# ---------------------------------------------------------------------------
# ── PERSISTENT TOP NAVIGATION BAR ──────────────────────────────────────────
# ---------------------------------------------------------------------------
def render_top_nav(chunk_count, user_email):
    user_initial = (user_email[0].upper()) if user_email else "U"
    nav_html = (
        '<div class="top-nav">'
        '<a href="/?page=dashboard" target="_parent" class="nav-brand">'
        '<span class="nav-brand-logo">📊</span>'
        '<span class="nav-brand-name">FinAnalyst AI</span>'
        '</a>'
        '<div class="nav-menu">'
        '<div class="nav-item-dropdown">'
        '<span class="dropdown-trigger">🚀 Product</span>'
        '<div class="dropdown-content">'
        '<div style="font-weight:600; color:#00F0FF; margin-bottom:0.4rem; padding:0.2rem 0.8rem; font-size:0.85rem;">Features</div>'
        '<div class="dropdown-item">💬 Chat Interface</div>'
        '<div class="dropdown-item">📋 Result Sheets</div>'
        '<div class="dropdown-item">📤 Auto Ingestion</div>'
        '</div>'
        '</div>'
        '<div class="nav-item-dropdown">'
        '<span class="dropdown-trigger">📚 Resources</span>'
        '<div class="dropdown-content">'
        '<div style="font-weight:600; color:#00F0FF; margin-bottom:0.4rem; padding:0.2rem 0.8rem; font-size:0.85rem;">Docs & APIs</div>'
        '<div class="dropdown-item">📖 Documentation</div>'
        '<div class="dropdown-item">🔑 API Credentials</div>'
        '<div class="dropdown-item">📊 Financial RAG Info</div>'
        '</div>'
        '</div>'
        '<div class="nav-item-dropdown">'
        '<span class="dropdown-trigger">📁 Database Status</span>'
        '<div class="dropdown-content">'
        '<div style="font-weight:600; color:#00F0FF; margin-bottom:0.5rem; padding:0.2rem 0.8rem; font-size:0.85rem;">ChromaDB Status</div>'
        f'<div class="dropdown-item" style="cursor:default;">📚 Indexed Chunks: <strong>{chunk_count}</strong></div>'
        '<div class="dropdown-item" style="cursor:default;">🤖 Model: <span style="font-family:monospace; color:#E2E8F0;">gemini-2.5-flash</span></div>'
        '<div class="dropdown-item" style="cursor:default;">📂 Store: <span style="font-family:monospace; color:#E2E8F0;">chroma_db</span></div>'
        '</div>'
        '</div>'
        '</div>'
        '<div class="nav-controls">'
        f'<span class="user-avatar" title="{user_email}">{user_initial}</span>'
        '<a href="/?page=logout" target="_parent" class="nav-btn nav-btn-outline">Sign Out</a>'
        '</div>'
        '</div>'
    )
    st.markdown(nav_html, unsafe_allow_html=True)

render_top_nav(chunk_count, st.session_state.auth_user)


# Load Agent Functions
ask_question, generate_result_sheet, agent_error = load_agent()
if agent_error:
    st.error(f"⚠️ Could not load agent: {agent_error}")
    st.info("Make sure all dependencies are installed and your GOOGLE_API_KEY is set in .env")
    st.stop()


# ---------------------------------------------------------------------------
# ── DASHBOARD LAYOUT (Main Column vs Control Panel Column) ──────────────────
# ---------------------------------------------------------------------------
col_main, col_control = st.columns([3, 1], gap="medium")

# ===========================================================================
# LEFT COLUMN — CHAT AND REPORT GENERATOR
# ===========================================================================
with col_main:
    
    # Page Header
    st.markdown(textwrap.dedent("""
    <div class="page-header">
        <h1>📊 AI Financial Analyst</h1>
        <p>Ask questions about your financial documents or generate structured analysis reports — powered by RAG and Gemini AI.</p>
    </div>
    """), unsafe_allow_html=True)

    # Main Tabs
    tab_chat, tab_report = st.tabs(["💬  Chat", "📋  Result Sheet"])

    # ── TAB 1: Chat ──
    with tab_chat:
        # Empty state
        if not st.session_state.messages:
            st.markdown(textwrap.dedent("""
            <div style="text-align:center; padding: 3rem 1rem; color: #94A3B8;">
                <div style="font-size:3rem; margin-bottom:1rem;">💬</div>
                <div style="font-size:1.1rem; color:#FFFFFF; font-weight:600;">Start a conversation</div>
                <div style="font-size:0.85rem; margin-top:0.5rem; color:#94A3B8;">
                    Ask anything about your uploaded financial documents.<br>
                    Try: <em>"What is the company's revenue growth?"</em>
                </div>
            </div>
            """), unsafe_allow_html=True)

        # Render chat history
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sources"):
                    with st.expander("📎 Source Documents", expanded=False):
                        for src in msg["sources"]:
                            st.markdown(f"**{src['source']}** — Page {src['page']}")
                            st.caption(src["content"])

        # Clear chat button
        col_spacer, col_clear = st.columns([6, 1])
        with col_clear:
            if st.session_state.messages:
                if st.button("🗑️ Clear", help="Clear chat history", key="clear_chat_btn"):
                    st.session_state.messages = []
                    st.rerun()

        # Chat input
        if prompt := st.chat_input("Ask a financial question..."):
            if not os.getenv("GOOGLE_API_KEY"):
                st.error("Please add your GOOGLE_API_KEY to .env or enter it in the API configuration section.")
                st.stop()

            # Show user message
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # Generate response
            with st.chat_message("assistant"):
                with st.spinner("Searching documents and thinking..."):
                    try:
                        result = ask_question(prompt, k=5)
                        answer = result["answer"]
                        sources = result.get("sources", [])
                    except Exception as e:
                        answer = f"❌ Error: {e}"
                        sources = []

                st.markdown(answer)

                if sources:
                    with st.expander("📎 Source Documents", expanded=False):
                        for src in sources:
                            st.markdown(f"**{src['source']}** — Page {src['page']}")
                            st.caption(src["content"])

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })

    # ── TAB 2: Result Sheet ──
    with tab_report:
        st.markdown(textwrap.dedent("""
        <div style="margin-bottom: 1.5rem;">
            <div style="font-size:0.95rem; color:#94A3B8; line-height:1.6;">
                Generate a structured <strong style="color:#00F0FF;">4-section financial analysis report</strong> for any
                company whose documents are in the database. The report covers:
                Executive Summary · Key Market Risks · Strategic Tech Initiatives · Financial Health Indicators.
            </div>
        </div>
        """), unsafe_allow_html=True)

        col_input, col_btn = st.columns([3, 1])

        with col_input:
            company_name = st.text_input(
                "Company Name",
                placeholder="e.g. Apple Inc., Tesla, Microsoft...",
                label_visibility="collapsed",
                key="company_report_input"
            )

        with col_btn:
            generate_clicked = st.button(
                "⚡ Generate Report",
                use_container_width=True,
                type="primary",
                disabled=not company_name.strip(),
                key="gen_report_btn"
            )

        # Generate Report
        if generate_clicked and company_name.strip():
            if not os.getenv("GOOGLE_API_KEY"):
                st.error("Please add your GOOGLE_API_KEY to .env or enter it in the API configuration section.")
            else:
                with st.spinner(f"Generating report for **{company_name}**... takes ~15 seconds."):
                    try:
                        report = generate_result_sheet(company_name.strip(), k=10)
                        st.session_state.report_content = report
                        st.session_state.report_company = company_name.strip()
                    except Exception as e:
                        st.error(f"❌ Report generation failed: {e}")
                        st.session_state.report_content = ""

        # Display Report
        if st.session_state.report_content:
            st.divider()

            col_title, col_dl = st.columns([5, 1])
            with col_title:
                st.markdown(
                    f"<h3 style='color:#FFFFFF; margin:0;'>📄 Report: {st.session_state.report_company}</h3>",
                    unsafe_allow_html=True,
                )
            with col_dl:
                st.download_button(
                    label="⬇️ Download .md",
                    data=st.session_state.report_content,
                    file_name=f"{st.session_state.report_company.replace(' ', '_')}_financial_report.md",
                    mime="text/markdown",
                    use_container_width=True,
                    key="dl_report_btn"
                )

            # Render report
            st.markdown(
                f'<div class="report-container">{st.session_state.report_content}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(st.session_state.report_content)

        elif not generate_clicked:
            st.markdown(textwrap.dedent("""
            <div style="text-align:center; padding: 3rem 1rem; color: #94A3B8;">
                <div style="font-size:3rem; margin-bottom:1rem;">📋</div>
                <div style="font-size:1.1rem; color:#FFFFFF; font-weight:600;">No report generated yet</div>
                <div style="font-size:0.85rem; margin-top:0.5rem; color:#94A3B8;">
                    Enter a company name above and click Generate Report.
                </div>
            </div>
            """), unsafe_allow_html=True)


# ===========================================================================
# RIGHT COLUMN — DATABASE & CONTROL PANELS
# ===========================================================================
with col_control:
    
    # 1. API Configuration Panel
    st.markdown('<div class="glass-card"><h4>🔑 API Configuration</h4>', unsafe_allow_html=True)
    api_key_env = os.getenv("GOOGLE_API_KEY", "")
    
    if api_key_env:
        st.markdown('<div style="color:#00FFC2; font-weight:600; font-size:0.88rem; display:flex; align-items:center; gap:0.4rem;">'
                    '<span>✓</span> API key loaded from .env</div>', unsafe_allow_html=True)
    else:
        api_key_input = st.text_input(
            "Google API Key",
            type="password",
            placeholder="AIza...",
            help="Get your key at aistudio.google.com/app/apikey",
            key="api_key_manual_input"
        )
        if api_key_input:
            os.environ["GOOGLE_API_KEY"] = api_key_input
            st.success("✅ Key set for this session")
    st.markdown('</div>', unsafe_allow_html=True)

    # 2. Database Controls Panel
    st.markdown('<div class="glass-card"><h4>📁 Database Control</h4>', unsafe_allow_html=True)
    if st.button("🔄 Refresh Status", use_container_width=True, key="db_refresh_btn"):
        st.session_state.db_chunk_count = _get_db_count()
        st.rerun()

    if chunk_count > 0:
        st.markdown(f'<div style="color:#00FFC2; font-weight:600; font-size:0.88rem; margin-bottom:0.5rem;">'
                    f'✓ Vector DB ready ({chunk_count} chunks)</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="color:#D35D4A; font-weight:600; font-size:0.88rem; margin-bottom:0.5rem;">'
                    '⚠ Vector DB is empty. Upload a PDF.</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # 3. Document Upload Panel
    st.markdown('<div class="glass-card"><h4>📤 Ingest Documents</h4>', unsafe_allow_html=True)
    st.markdown("<p style='font-size:0.8rem; color:#94A3B8; margin-bottom:0.8rem;'>"
                "Upload PDF reports to ingest them into the vector database.</p>", unsafe_allow_html=True)

    uploaded_files = st.file_uploader(
        "Drop PDFs here",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key="pdf_uploader_widget"
    )

    if uploaded_files:
        new_files = [uf for uf in uploaded_files if uf.name not in st.session_state.ingested_files]
        if new_files:
            saved = []
            for uf in new_files:
                dest = os.path.join(DATA_DIR, uf.name)
                with open(dest, "wb") as f:
                    f.write(uf.getbuffer())
                saved.append(uf.name)
                st.session_state.ingested_files.append(uf.name)

            st.session_state.ingestion_status = "running"
            st.session_state.ingestion_message = f"Ingesting {len(saved)} new file(s)..."

            result_holder = [None]
            def _worker():
                ok, msg = _run_ingestion_pipeline()
                result_holder[0] = (ok, msg)

            t = threading.Thread(target=_worker, daemon=True)
            t.start()

            with st.spinner(f"Processing {len(saved)} new file(s)..."):
                t.join(timeout=300)

            if result_holder[0]:
                ok, msg = result_holder[0]
                if ok:
                    st.session_state.ingestion_status = "done"
                    st.session_state.ingestion_message = msg
                    st.session_state.db_chunk_count = _get_db_count()
                    st.success(f"✅ {msg}")
                else:
                    st.session_state.ingestion_status = "error"
                    st.session_state.ingestion_message = msg
                    st.error(f"❌ Ingestion failed: {msg}")
            else:
                st.warning("⏳ Processing in background — refresh in a moment.")
            st.rerun()

    # Show ingestion status
    if st.session_state.ingestion_status == "done":
        st.markdown('<div style="color:#00FFC2; font-size:0.8rem;">✓ Last ingestion: complete</div>', unsafe_allow_html=True)
    elif st.session_state.ingestion_status == "error":
        st.markdown('<div style="color:#D35D4A; font-size:0.8rem;">❌ Last ingestion: failed</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 4. Powered by info
    st.markdown(
        "<p style='font-size:0.75rem; color:#5C5052; text-align:center; margin-top:2rem;'>"
        "Powered by Gemini 2.5 Flash · ChromaDB · LangChain</p>",
        unsafe_allow_html=True,
    )
