"""
🏛️ CivicAI — Citizen Portal
Includes: Login/Signup, previous cases history, smart escalation, SLA display.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import data_store as db
import ai_engine as ai

st.set_page_config(
    page_title="CivicAI — Citizen Portal",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=Outfit:wght@300;400;500;600;700&display=swap');
:root {
    --navy: #0d1b2a;
    --navy-mid: #1b2d42;
    --slate: #2d4a6b;
    --gold: #c9a84c;
    --gold-light: #e8c97a;
    --sky: #4a9eda;
    --surface: #f4f7fb;
    --surface-2: #eef2f8;
    --border: #d4dde8;
    --text-primary: #0d1b2a;
    --text-secondary: #4a6280;
    --text-muted: #8fa3bb;
}
*, body, [class*="css"] { font-family: 'Outfit', sans-serif; }

[data-testid="stSidebar"] {
    background: linear-gradient(175deg, var(--navy) 0%, var(--navy-mid) 100%) !important;
    border-right: 1px solid rgba(74,158,218,0.15);
}
[data-testid="stSidebar"] * { color: #b8cfe6 !important; }
[data-testid="stSidebar"] h3 { color: #e8f2fb !important; font-family:'Playfair Display',serif !important; }
.main { background: var(--surface); }
[data-testid="stSidebarNav"] { display: none !important; }
section[data-testid="stSidebarNavItems"] { display: none !important; }

/* ── Auth card ── */
.auth-card {
    max-width: 460px; margin: 3rem auto; background: white;
    border-radius: 24px; padding: 2.5rem;
    box-shadow: 0 8px 40px rgba(13,27,42,0.12); border: 1px solid var(--border);
    text-align: center;
}
.auth-card h2 { font-family:'Playfair Display',serif; color:var(--navy); font-size:1.7rem; margin:0 0 0.3rem; }
.auth-card p { color:var(--text-secondary); font-size:0.85rem; margin:0 0 1.5rem; }

/* ── Civic header ── */
.civic-header {
    background: linear-gradient(135deg, var(--navy) 0%, var(--navy-mid) 55%, var(--slate) 100%);
    padding: 1.4rem 2rem; border-radius: 20px; margin-bottom: 1.2rem;
    position: relative; overflow: hidden; box-shadow: 0 8px 32px rgba(13,27,42,0.22);
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 2px solid var(--gold);
}
.civic-header::before {
    content: ''; position: absolute; top: -40px; right: -40px;
    width: 140px; height: 140px; border-radius: 50%;
    background: radial-gradient(circle, rgba(201,168,76,0.12), transparent 70%);
    pointer-events: none;
}
.civic-header h1 { font-family:'Playfair Display',serif; color:#f0f6fc !important; font-size:1.7rem; margin:0; letter-spacing:-0.3px; }
.civic-header p { color:#8bb8d9 !important; margin:0.2rem 0 0; font-size:0.83rem; font-weight:300; }
.case-id-badge {
    display:inline-block; background:rgba(59,130,246,0.2); border:1px solid rgba(59,130,246,0.4);
    color:#93c5fd !important; padding:0.2rem 0.7rem; border-radius:999px;
    font-size:0.72rem; font-weight:600; margin-top:0.4rem;
}
.user-badge {
    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25);
    color: #e2e8f0 !important; padding: 0.35rem 0.9rem; border-radius: 999px;
    font-size: 0.78rem; font-weight: 600; white-space: nowrap;
}

/* ── Previous cases panel ── */
.prev-case-card {
    background: white; border: 1px solid #e2e8f0; border-radius: 14px;
    padding: 0.85rem 1.1rem; margin: 0.5rem 0; cursor: pointer;
    transition: box-shadow 0.15s;
}
.prev-case-card:hover { box-shadow: 0 4px 14px rgba(0,0,0,0.08); }
.prev-case-title { font-weight: 700; font-size: 0.84rem; color: #1e293b; margin-bottom: 0.2rem; }
.prev-case-meta { font-size: 0.72rem; color: #94a3b8; }

.scenario-label { font-size:0.72rem; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:0.5rem; }

div[data-testid="stHorizontalBlock"] .stButton > button {
    border-radius:20px !important; font-size:0.76rem !important; padding:0.3rem 0.6rem !important;
    font-weight:500 !important; border:1.5px solid #bfdbfe !important; background:white !important;
    color:#1e40af !important; box-shadow:0 1px 4px rgba(30,64,175,0.08) !important;
    transition:all 0.15s ease !important; white-space:normal !important; height:auto !important; min-height:2.2rem !important;
}
div[data-testid="stHorizontalBlock"] .stButton > button:hover {
    background:#1e40af !important; color:white !important; border-color:#1e40af !important;
    box-shadow:0 3px 10px rgba(30,64,175,0.25) !important; transform:translateY(-1px) !important;
}

.chat-wrap {
    background:white; border-radius:20px; padding:1.2rem;
    min-height:340px; max-height:440px; overflow-y:auto;
    border:1px solid #e2e8f0; box-shadow:0 2px 16px rgba(0,0,0,0.05); margin-bottom:0.75rem;
}
.msg-user-wrap { text-align:right; margin:0.55rem 0; }
.msg-user {
    display:inline-block; background:linear-gradient(135deg,#1e40af,#1d4ed8); color:white;
    padding:0.65rem 1rem; border-radius:18px 18px 4px 18px; max-width:68%;
    font-size:0.87rem; line-height:1.55; text-align:left; box-shadow:0 2px 8px rgba(30,64,175,0.2);
}
.msg-bot-wrap { text-align:left; margin:0.55rem 0; }
.msg-bot {
    display:inline-block; background:#f8fafc; color:#1e293b; padding:0.65rem 1rem;
    border-radius:18px 18px 18px 4px; max-width:75%; border:1px solid #e2e8f0;
    font-size:0.87rem; line-height:1.55; box-shadow:0 2px 8px rgba(0,0,0,0.04);
}
.msg-officer {
    display:inline-block; background:linear-gradient(135deg,#064e3b,#065f46); color:white;
    padding:0.65rem 1rem; border-radius:18px 18px 18px 4px; max-width:75%;
    font-size:0.87rem; line-height:1.55; box-shadow:0 2px 8px rgba(6,78,59,0.25);
}
.msg-label { font-size:0.63rem; color:#94a3b8; font-weight:700; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:0.12rem; }

.escalation-notice {
    background:linear-gradient(135deg,#fffbeb,#fef3c7); border:1px solid #fbbf24;
    border-left:4px solid #f59e0b; padding:0.85rem 1.1rem; border-radius:0 14px 14px 0; margin:0.7rem 0;
}
.escalation-notice h4 { color:#92400e; margin:0 0 0.2rem; font-size:0.86rem; }
.escalation-notice p { color:#78350f; margin:0; font-size:0.8rem; }

.sla-bar-wrap { background:#f1f5f9; border-radius:999px; height:6px; width:100%; margin:0.3rem 0; }
.sla-bar-fill { height:6px; border-radius:999px; }

.status-pill { display:inline-flex; align-items:center; gap:0.3rem; padding:0.22rem 0.65rem; border-radius:999px; font-size:0.68rem; font-weight:700; }
.status-open { background:#dbeafe; color:#1e40af; }
.status-ongoing { background:#fef3c7; color:#92400e; }
.status-escalated { background:#fef3c7; color:#92400e; }
.status-resolved { background:#dcfce7; color:#166534; }
.status-closed { background:#f1f5f9; color:#64748b; }

.ai-status { display:inline-flex; align-items:center; gap:0.4rem; background:#f0fdf4; border:1px solid #86efac; color:#166534; padding:0.3rem 0.8rem; border-radius:999px; font-size:0.72rem; font-weight:600; }
.ai-dot { width:7px; height:7px; border-radius:50%; background:#22c55e; animation:pulse 1.8s infinite; }
@keyframes pulse { 0%,100%{opacity:1;transform:scale(1);} 50%{opacity:0.5;transform:scale(0.85);} }

.stTextInput>div>div>input {
    border-radius:10px !important; border:1.5px solid var(--border) !important;
    font-size:0.88rem !important; padding:0.6rem 1rem !important;
    color: var(--text-primary) !important; background: white !important;
    transition: border-color 0.2s, box-shadow 0.2s !important;
}
.stTextInput>div>div>input:focus {
    border-color: var(--sky) !important;
    box-shadow: 0 0 0 3px rgba(74,158,218,0.15) !important;
}
.stTextInput>div>div>input::placeholder { color: var(--text-muted) !important; }
.stTextInput > label { font-size:0.82rem !important; font-weight:600 !important; color:var(--text-secondary) !important; }
.stButton>button { border-radius:10px !important; font-weight:600 !important; font-size:0.85rem !important; letter-spacing:0.2px !important; }
</style>
""", unsafe_allow_html=True)


# ── Session init ──────────────────────────────────────────────────────────────
for k, v in {
    "case_id": None, "api_configured": False, "gemini_model": None,
    "chat_messages": [], "escalated": False, "resolved": False,
    "attempt_count": 0, "prefill_input": "",
    # Auth
    "citizen_logged_in": False, "citizen_username": "",
    "citizen_display": "", "citizen_phone": "",
    # UI
    "auth_tab": "login",       # "login" | "signup"
    "portal_role": None,           # "citizen" | "officer" | None
    "view_mode": "chat",       # "chat" | "history"
    "viewing_case_id": None,   # when browsing a past case
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

ai.ensure_configured()


# ══════════════════════════════════════════════════════════════════════════════
#  AUTH SCREEN  (shown when not logged in)
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.citizen_logged_in:
    st.markdown("""
    <style>
    [data-testid="stSidebar"]{display:none}
    [data-testid="stSidebarNav"]{display:none}
    section[data-testid="stSidebarNavItems"]{display:none}
    </style>""", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1.5, 1])
    with center:

        # ── STEP 1: Role Selection ────────────────────────────────────────────
        if st.session_state.portal_role is None:
            st.markdown("""
            <style>
            @keyframes fadeUp {
                from { opacity:0; transform:translateY(18px); }
                to   { opacity:1; transform:translateY(0); }
            }
            .portal-hero {
                text-align:center; padding:2.5rem 0 2rem;
                animation: fadeUp 0.5s ease both;
            }
            .portal-emblem {
                width:80px; height:80px; border-radius:22px;
                background: linear-gradient(145deg, #2d4a6b, #1b2d42);
                display:flex; align-items:center; justify-content:center;
                margin:0 auto 1.2rem;
                box-shadow: 0 0 0 2px rgba(201,168,76,0.7), 0 12px 32px rgba(0,0,0,0.4);
                font-size:2.2rem; line-height:1;
            }
            .portal-title {
                font-family:'Playfair Display',serif;
                color:#ffffff; font-size:2rem; font-weight:700;
                margin:0 0 0.2rem; letter-spacing:-0.5px;
                text-shadow: 0 2px 12px rgba(0,0,0,0.3);
            }
            .portal-sub {
                color:#b8cfe6; font-size:0.88rem; margin:0; font-weight:400;
            }
            .portal-divider {
                width:40px; height:2px;
                background:linear-gradient(90deg,#c9a84c,#e8c97a);
                border-radius:2px; margin:1rem auto 1.5rem;
            }
            .role-prompt {
                color:#8fa3bb; font-size:0.8rem; font-weight:500;
                text-transform:uppercase; letter-spacing:1.5px; margin-bottom:1.4rem;
            }
            /* Single card-button — each role is ONE unified clickable element */
            .role-btn-c > button, .role-btn-o > button {
                width: 100% !important;
                height: auto !important;
                min-height: 220px !important;
                border-radius: 20px !important;
                padding: 2rem 1.5rem !important;
                display: flex !important;
                flex-direction: column !important;
                align-items: center !important;
                justify-content: center !important;
                gap: 0.5rem !important;
                white-space: normal !important;
                line-height: 1.4 !important;
                cursor: pointer !important;
                transition: transform 0.2s, box-shadow 0.2s !important;
                position: relative !important;
                overflow: hidden !important;
            }
            .role-btn-c > button {
                background: white !important;
                color: #0d1b2a !important;
                border: 1.5px solid #d4dde8 !important;
                box-shadow: 0 4px 20px rgba(13,27,42,0.07) !important;
            }
            .role-btn-c > button::before {
                content: '' !important;
                position: absolute !important; top: 0 !important; left: 0 !important; right: 0 !important;
                height: 4px !important;
                background: linear-gradient(90deg,#4a9eda,#2d6fa8) !important;
                border-radius: 20px 20px 0 0 !important;
            }
            .role-btn-c > button:hover {
                transform: translateY(-4px) !important;
                box-shadow: 0 10px 32px rgba(74,158,218,0.22) !important;
                border-color: #4a9eda !important;
                background: white !important; color: #0d1b2a !important;
            }
            .role-btn-o > button {
                background: white !important;
                color: #0d1b2a !important;
                border: 1.5px solid #d4dde8 !important;
                box-shadow: 0 4px 20px rgba(13,27,42,0.07) !important;
            }
            .role-btn-o > button::before {
                content: '' !important;
                position: absolute !important; top: 0 !important; left: 0 !important; right: 0 !important;
                height: 4px !important;
                background: linear-gradient(90deg,#c9a84c,#e8c97a) !important;
                border-radius: 20px 20px 0 0 !important;
            }
            .role-btn-o > button:hover {
                transform: translateY(-4px) !important;
                box-shadow: 0 10px 32px rgba(201,168,76,0.22) !important;
                border-color: #c9a84c !important;
                background: white !important; color: #0d1b2a !important;
            }
            .role-icon { font-size:2.4rem; display:block; margin-bottom:0.5rem; }
            .role-name { font-family:'Playfair Display',serif; font-size:1.15rem; font-weight:700; color:#0d1b2a; margin:0 0 0.3rem; }
            .role-desc-text { font-size:0.76rem; color:#8fa3bb; line-height:1.5; }
            </style>
            """, unsafe_allow_html=True)

            st.markdown("""
            <div class="portal-hero">
                <div class="portal-emblem">🏛️</div>
                <div class="portal-title">CivicAI Portal</div>
                <div class="portal-sub">Government Service Management System</div>
                <div class="portal-divider"></div>
                <div class="role-prompt">Select your role to continue</div>
            </div>
            """, unsafe_allow_html=True)

            col_c, col_o = st.columns(2, gap="medium")

            with col_c:
                st.markdown('<div class="role-btn-c">', unsafe_allow_html=True)
                if st.button(
                    "🧑‍💼\n\nCitizen\n\nFile complaints & track your cases in real time",
                    use_container_width=True, key="btn_citizen"
                ):
                    st.session_state.portal_role = "citizen"
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

            with col_o:
                st.markdown('<div class="role-btn-o">', unsafe_allow_html=True)
                if st.button(
                    "👮\n\nOfficer\n\nManage cases, respond to citizens & track SLA compliance",
                    use_container_width=True, key="btn_officer"
                ):
                    st.switch_page("pages/1_Officer_Dashboard.py")
                st.markdown('</div>', unsafe_allow_html=True)

        # ── STEP 2: Citizen Auth ──────────────────────────────────────────────
        else:
            st.markdown("""
            <style>
            @keyframes fadeUp { from{opacity:0;transform:translateY(14px);} to{opacity:1;transform:translateY(0);} }
            .auth-panel {
                background:white; border-radius:22px; padding:2.2rem 2rem 1.8rem;
                box-shadow:0 6px 32px rgba(13,27,42,0.1); border:1px solid #d4dde8;
                animation: fadeUp 0.4s ease both;
            }
            .auth-header { text-align:center; margin-bottom:1.6rem; }
            .auth-icon-wrap {
                width:60px; height:60px; border-radius:16px;
                background:linear-gradient(145deg,#2d6fa8,#4a9eda);
                display:flex; align-items:center; justify-content:center;
                margin:0 auto 1rem; box-shadow:0 6px 18px rgba(74,158,218,0.3);
                font-size:1.6rem; line-height:1;
            }
            .auth-title { font-family:'Playfair Display',serif; color:#0d1b2a; font-size:1.55rem; font-weight:700; margin:0 0 0.25rem; }
            .auth-subtitle { color:#8fa3bb; font-size:0.83rem; margin:0; }
            .auth-divider { width:32px; height:2px; background:linear-gradient(90deg,#4a9eda,#2d6fa8); border-radius:2px; margin:0.8rem auto 0; }
            .stTabs [data-baseweb="tab-list"] {
                background:#f4f7fb !important; border-radius:12px !important;
                padding:3px !important; border:1px solid #d4dde8 !important; gap:2px !important;
            }
            .stTabs [data-baseweb="tab"] {
                border-radius:10px !important; font-weight:600 !important;
                font-size:0.83rem !important; color:#8fa3bb !important;
                padding:0.45rem 1rem !important;
            }
            .stTabs [aria-selected="true"] {
                background:white !important; color:#0d1b2a !important;
                box-shadow:0 1px 8px rgba(13,27,42,0.1) !important;
            }
            .stFormSubmitButton > button[kind="primary"],
            .stFormSubmitButton > button {
                background:linear-gradient(135deg,#2d6fa8,#4a9eda) !important;
                color:white !important; border:none !important;
                border-radius:10px !important; font-weight:700 !important;
                font-size:0.88rem !important; letter-spacing:0.3px !important;
                box-shadow:0 4px 14px rgba(74,158,218,0.3) !important;
                transition:transform 0.15s, box-shadow 0.15s !important;
                padding:0.65rem 1.2rem !important;
            }
            </style>
            """, unsafe_allow_html=True)

            if st.button("← Back", key="btn_back_role"):
                st.session_state.portal_role = None
                st.rerun()

            st.markdown("""
            <div class="auth-panel">
                <div class="auth-header">
                    <div class="auth-icon-wrap">🧑‍💼</div>
                    <div class="auth-title">Citizen Portal</div>
                    <div class="auth-subtitle">Sign in to track your cases, or continue as guest</div>
                    <div class="auth-divider"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

            with tab_login:
                with st.form("login_form"):
                    uname = st.text_input("Username", placeholder="your_username")
                    pwd   = st.text_input("Password", type="password", placeholder="••••••••")
                    col1, col2 = st.columns(2)
                    with col1:
                        login_btn = st.form_submit_button("Sign In →", use_container_width=True, type="primary")
                    with col2:
                        guest_btn = st.form_submit_button("Continue as Guest", use_container_width=True)

                if login_btn:
                    result = db.login_citizen(uname, pwd)
                    if result["ok"]:
                        c = result["citizen"]
                        st.session_state.citizen_logged_in = True
                        st.session_state.citizen_username  = c["username"]
                        st.session_state.citizen_display   = c["full_name"]
                        st.session_state.citizen_phone     = c.get("phone", "")
                        st.success(f"Welcome back, {c['full_name']}!")
                        st.rerun()
                    else:
                        st.error(f"❌ {result['error']}")

                if guest_btn:
                    st.session_state.citizen_logged_in = True
                    st.session_state.citizen_username  = ""
                    st.session_state.citizen_display   = "Guest"
                    st.rerun()

            with tab_signup:
                with st.form("signup_form"):
                    new_fullname = st.text_input("Full Name", placeholder="Priya Sharma")
                    new_phone    = st.text_input("Phone Number", placeholder="9876543210")
                    new_uname    = st.text_input("Choose Username", placeholder="priya_sharma")
                    new_pwd      = st.text_input("Choose Password", type="password", placeholder="Min 6 characters")
                    new_pwd2     = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                    signup_btn   = st.form_submit_button("Create Account →", use_container_width=True, type="primary")

                if signup_btn:
                    if new_pwd != new_pwd2:
                        st.error("❌ Passwords do not match.")
                    else:
                        result = db.register_citizen(new_uname, new_pwd, new_fullname, new_phone)
                        if result["ok"]:
                            st.success("✅ Account created! Please sign in.")
                        else:
                            st.error(f"❌ {result['error']}")

    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR  (shown when logged in)
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🏛️ CivicAI")
    if st.session_state.citizen_display != "Guest":
        st.markdown(f"**👤 {st.session_state.citizen_display}**")
        st.caption(f"@{st.session_state.citizen_username}")
    else:
        st.caption("Browsing as Guest")
    st.markdown("---")

    if st.session_state.get("api_configured"):
        st.markdown('<div class="ai-status"><div class="ai-dot"></div>AI Online</div>', unsafe_allow_html=True)
    else:
        st.warning("⚠️ AI offline — set GEMINI_API_KEY in .env")

    st.markdown("---")
    stats = db.load_stats()
    st.markdown("**📊 Stats**")
    c1, c2 = st.columns(2)
    c1.metric("Total", stats.get("total_cases", 0))
    c2.metric("Resolved", stats.get("resolved", 0))
    deflection = round(stats.get("auto_resolved", 0) / stats["total_cases"] * 100) if stats.get("total_cases", 0) > 0 else 0
    c1.metric("Escalated", stats.get("escalated", 0))
    c2.metric("Deflection", f"{deflection}%")

    st.markdown("---")

    # Navigation buttons
    if st.session_state.citizen_username:
        if st.button("💬 New Chat", use_container_width=True, type="primary"):
            st.session_state.view_mode = "chat"
            st.session_state.viewing_case_id = None
            st.session_state.case_id = None
            st.session_state.escalated = False
            st.session_state.resolved = False
            st.session_state.attempt_count = 0
            st.rerun()
        if st.button("📂 My Past Cases", use_container_width=True):
            st.session_state.view_mode = "history"
            st.rerun()
    else:
        if st.button("🔄 New Case", use_container_width=True):
            st.session_state.case_id = None
            st.session_state.escalated = False
            st.session_state.resolved = False
            st.session_state.attempt_count = 0
            st.rerun()

    # Current case info
    if st.session_state.case_id and st.session_state.view_mode == "chat":
        st.markdown("---")
        st.markdown("**Current Case**")
        st.code(st.session_state.case_id, language=None)
        _s = "escalated" if st.session_state.escalated else ("resolved" if st.session_state.resolved else "open")
        st.markdown(f'<span class="status-pill status-{_s}">{_s.upper()}</span>', unsafe_allow_html=True)
        if st.session_state.escalated:
            _case = db.get_case(st.session_state.case_id)
            if _case:
                sla = db.get_sla_status(_case)
                if sla["deadline"]:
                    col = "#ef4444" if sla["breached"] else ("#f59e0b" if sla["pct_elapsed"] > 70 else "#22c55e")
                    st.markdown(f"**SLA:** {sla['label']}")
                    st.markdown(
                        f'<div class="sla-bar-wrap"><div class="sla-bar-fill" style="width:{sla["pct_elapsed"]}%;background:{col};"></div></div>',
                        unsafe_allow_html=True
                    )

    st.markdown("---")
    if st.button("🚪 Sign Out", use_container_width=True):
        for k in ["citizen_logged_in", "citizen_username", "citizen_display",
                  "case_id", "escalated", "resolved", "attempt_count",
                  "view_mode", "viewing_case_id"]:
            st.session_state[k] = False if k == "citizen_logged_in" else (None if "id" in k else ("" if isinstance(st.session_state.get(k), str) else 0 if isinstance(st.session_state.get(k), int) else False))
        st.session_state.citizen_logged_in = False
        st.session_state.portal_role = None
        st.session_state.view_mode = "chat"
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  VIEW: PAST CASES HISTORY
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.view_mode == "history":
    st.markdown("""
    <div class="civic-header">
        <div>
            <h1>📂 My Cases</h1>
            <p>All your previously filed support cases</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    past_cases = db.get_citizen_cases(st.session_state.citizen_username)

    if not past_cases:
        st.info("You haven't filed any cases yet. Start a new chat to get help!")
    else:
        # If viewing a specific past case
        if st.session_state.viewing_case_id:
            vc = db.get_case(st.session_state.viewing_case_id)
            if vc:
                if st.button("← Back to My Cases", use_container_width=False):
                    st.session_state.viewing_case_id = None
                    st.rerun()
                st.markdown("---")
                vstatus = vc["status"]
                vpriority = vc.get("priority", "low")
                is_vc_ongoing = vstatus in ("open", "escalated")
                vc_disp = "🟡 Ongoing" if is_vc_ongoing else ("🟢 Resolved" if vstatus == "resolved" else "⚫ Closed")
                vc_bg = "#fef3c7" if is_vc_ongoing else ("#dcfce7" if vstatus == "resolved" else "#f1f5f9")
                vc_fg = "#92400e" if is_vc_ongoing else ("#166534" if vstatus == "resolved" else "#64748b")
                vc_custom_title = vc.get("custom_title", "")
                st.markdown(f"#### {vc_custom_title if vc_custom_title else vc['case_id']}")
                if vc_custom_title:
                    st.caption(vc["case_id"])
                st.markdown(
                    f'<span style="background:{vc_bg};color:{vc_fg};padding:0.22rem 0.7rem;border-radius:999px;font-size:0.72rem;font-weight:700">{vc_disp}</span>&nbsp;'
                    f'<span style="background:#f1f5f9;color:#475569;padding:0.15rem 0.5rem;border-radius:999px;font-size:0.68rem;font-weight:700">{vpriority.upper()}</span>',
                    unsafe_allow_html=True
                )
                st.caption(f"Created: {vc.get('created_at','')[:16].replace('T',' ')}  ·  Messages: {len(vc.get('messages',[]))}")

                if vc.get("escalation_context", {}).get("summary"):
                    st.markdown(f"""
                    <div style="background:#fffbeb;border:1px solid #fbbf24;border-left:4px solid #f59e0b;
                    padding:0.75rem 1rem;border-radius:0 12px 12px 0;margin:0.75rem 0;font-size:0.83rem;color:#78350f">
                    <strong>Escalation Summary:</strong> {vc['escalation_context']['summary']}
                    </div>
                    """, unsafe_allow_html=True)

                # ── Edit case title / notes ────────────────────────────────────
                with st.expander("✏️ Edit Case Details", expanded=False):
                    with st.form(f"edit_{vc['case_id']}"):
                        edit_title = st.text_input(
                            "Case Title",
                            value=vc.get("custom_title", ""),
                            placeholder="E.g. 'Water supply issue - Sector 5'"
                        )
                        edit_desc = st.text_area(
                            "Your Notes / Additional Details",
                            value=vc.get("custom_description", ""),
                            placeholder="Add extra context, follow-up notes, or reference numbers...",
                            height=80,
                        )
                        col_sv, _ = st.columns([1, 2])
                        with col_sv:
                            do_save = st.form_submit_button("💾 Save", use_container_width=True, type="primary")
                    if do_save:
                        db.update_case(vc["case_id"],
                                       custom_title=edit_title.strip(),
                                       custom_description=edit_desc.strip())
                        st.success("✅ Saved!")
                        st.rerun()

                # Full conversation replay
                st.markdown("**Conversation:**")
                chat_html = '<div class="chat-wrap">'
                for msg in vc.get("messages", []):
                    role = msg["role"]
                    content = msg["content"].replace("\n", "<br>")
                    ts = msg.get("timestamp", "")
                    lbl = msg.get("sender_label", "")
                    if role == "user":
                        chat_html += f'<div class="msg-user-wrap"><div class="msg-label" style="text-align:right">👤 You · {ts}</div><div class="msg-user">{content}</div></div>'
                    elif role == "officer":
                        chat_html += f'<div class="msg-bot-wrap"><div class="msg-label">🏛️ Officer {lbl} · {ts}</div><div class="msg-officer">{content}</div></div>'
                    else:
                        chat_html += f'<div class="msg-bot-wrap"><div class="msg-label">🤖 CivicAI · {ts}</div><div class="msg-bot">{content}</div></div>'
                chat_html += "</div>"
                st.markdown(chat_html, unsafe_allow_html=True)

                # Resume if still open/escalated
                if vstatus in ("open", "escalated"):
                    st.info("This case is still active.")
                    if st.button("💬 Resume This Case", type="primary"):
                        st.session_state.case_id = vc["case_id"]
                        st.session_state.escalated = (vstatus == "escalated")
                        st.session_state.resolved = False
                        st.session_state.view_mode = "chat"
                        st.session_state.viewing_case_id = None
                        st.rerun()
            else:
                st.error("Case not found.")
            st.stop()

        # Cases list
        for c in past_cases:
            cid = c["case_id"]
            cstatus = c["status"]
            is_ongoing  = cstatus in ("open", "escalated")
            disp_status = "Ongoing"  if is_ongoing         else ("Resolved" if cstatus == "resolved" else "Closed")
            st_bg       = "#fef3c7" if is_ongoing         else ("#dcfce7"  if cstatus == "resolved" else "#f1f5f9")
            st_fg       = "#92400e" if is_ongoing         else ("#166534"  if cstatus == "resolved" else "#64748b")
            st_dot      = "🟡"      if is_ongoing         else ("🟢"        if cstatus == "resolved" else "⚫")
            cnmsgs  = len(c.get("messages", []))
            cupdated = c.get("updated_at", "")[:16].replace("T", " ")
            custom_title = c.get("custom_title", "")
            if custom_title:
                headline = custom_title
            elif c.get("conversation_summary", {}).get("headline"):
                headline = c["conversation_summary"]["headline"]
            else:
                first_user = next((m["content"] for m in c.get("messages", []) if m["role"] == "user"), "")
                headline = first_user[:70] + ("..." if len(first_user) > 70 else "")

            col_card, col_btn = st.columns([5, 1])
            with col_card:
                st.markdown(
                    f'<div class="prev-case-card">'
                    f'<div class="prev-case-title">{headline or cid}</div>'
                    f'<div class="prev-case-meta">'
                    f'<span style="background:{st_bg};color:{st_fg};padding:0.1rem 0.5rem;border-radius:999px;font-size:0.65rem;font-weight:700">{st_dot} {disp_status}</span>'
                    f'&nbsp;·&nbsp; {cid} &nbsp;·&nbsp; {cnmsgs} msgs &nbsp;·&nbsp; {cupdated}'
                    f'</div></div>',
                    unsafe_allow_html=True
                )
            with col_btn:
                if st.button("View →", key=f"view_{cid}", use_container_width=True):
                    st.session_state.viewing_case_id = cid
                    st.rerun()

    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
#  VIEW: CHAT  (main support interface)
# ══════════════════════════════════════════════════════════════════════════════

# ── Lazy case creation — only when citizen sends first message ────────────────
case = db.get_case(st.session_state.case_id) if st.session_state.case_id else None
all_messages = case["messages"] if case else []
st.session_state.escalated = (case["status"] == "escalated") if case else False
st.session_state.resolved  = (case["status"] in ("resolved", "closed")) if case else False


# ── Message processor ─────────────────────────────────────────────────────────
def process_message(user_msg: str):
    # Lazy creation: register case on first message only
    if not st.session_state.case_id:
        citizen_name = st.session_state.citizen_display if st.session_state.citizen_display not in ("Guest", "") else "Unknown"
        new_id = db.create_case(citizen_name=citizen_name, citizen_username=st.session_state.citizen_username)
        st.session_state.case_id = new_id
        welcome = "Welcome to CivicAI! I'm here to help with government services. How can I help you today?"
        db.add_message(new_id, "assistant", welcome, "CivicAI")
    case_id = st.session_state.case_id
    db.add_message(case_id, "user", user_msg, "Citizen")

    if not st.session_state.escalated:
        signals = ai.quick_sentiment_check(user_msg)

        with st.spinner("CivicAI is thinking..."):
            current_case = db.get_case(case_id)
            response = ai.auto_resolve(current_case["messages"][:-1], user_msg)

        escalation_data = ai.detect_escalation(response)

        if signals["safety_issue"] and not escalation_data:
            escalation_data = {
                "ESCALATE": True, "reason": "safety",
                "summary": f"Citizen reported a safety emergency: {user_msg[:200]}",
                "recommended_action": "Dispatch emergency response team immediately.",
                "priority": "critical"
            }

        if not escalation_data and st.session_state.attempt_count >= 5:
            with st.spinner("Evaluating case complexity..."):
                current_case = db.get_case(case_id)
                decision = ai.decide_escalation(
                    current_case["messages"], user_msg,
                    attempt_count=st.session_state.attempt_count
                )
            real_reasons = {"safety", "complexity", "policy"}
            if (decision.get("should_escalate")
                    and decision.get("confidence", 0) >= 0.85
                    and decision.get("reason") in real_reasons):
                escalation_data = {
                    "ESCALATE": True,
                    "reason": decision["reason"],
                    "summary": decision["summary"],
                    "recommended_action": decision["recommended_action"],
                    "priority": decision["priority"],
                    "key_signals": decision.get("key_signals", []),
                }

        if escalation_data:
            db.escalate_case(case_id, escalation_data.get("reason", "unknown"),
                             escalation_data, escalation_data.get("priority", "medium"))
            current_case = db.get_case(case_id)
            with st.spinner("Summarizing case for officer..."):
                conv_summary = ai.summarize_conversation(current_case["messages"])
                sla_info = db.get_sla_status(db.get_case(case_id))
                copilot = ai.get_copilot(current_case["messages"], escalation_data, sla_info)
            db.update_case(case_id, copilot_suggestions=copilot, conversation_summary=conv_summary)

            priority = escalation_data.get("priority", "medium")
            sla_minutes = db.SLA_RULES.get(priority, 480)
            sla_h, sla_m = divmod(sla_minutes, 60)
            sla_label = f"{sla_h}h" if sla_h else f"{sla_m}m"
            bot_reply = (
                "I understand your concern and want to make sure you get the right help.\n\n"
                "**I've escalated your case to a human officer.**\n\n"
                f"📋 **Summary:** {escalation_data.get('summary', 'Your concern has been noted.')}\n\n"
                f"🔴 **Priority:** {priority.upper()}\n\n"
                f"⏱ **Response SLA:** An officer will respond within **{sla_label}**.\n\n"
                "You won't need to repeat anything — the officer has your full conversation history."
            )
            db.add_message(case_id, "assistant", bot_reply, "CivicAI")
            st.session_state.escalated = True

        else:
            db.add_message(case_id, "assistant", response, "CivicAI")
            st.session_state.attempt_count += 1
            if any(s in response.lower() for s in [
                "hope this helps", "is there anything else", "resolved",
                "have a great day", "anything else i can help"
            ]):
                db.resolve_case(case_id)
                db.mark_auto_resolved()
                st.session_state.resolved = True

            if st.session_state.attempt_count >= 7 and not st.session_state.escalated:
                recent_msgs = [m["content"] for m in db.get_case(case_id).get("messages", [])
                               if m["role"] == "user"][-3:]
                recent_text = " ".join(recent_msgs).lower()
                frustration_words = ["not working", "useless", "terrible", "help me", "nobody",
                                     "worst", "angry", "complaint", "supervisor", "not helping",
                                     "still", "again", "same problem", "fed up", "ridiculous"]
                if sum(1 for w in frustration_words if w in recent_text) >= 2:
                    forced_esc = {
                        "ESCALATE": True, "reason": "sentiment",
                        "summary": "Citizen frustrated after multiple AI exchanges.",
                        "recommended_action": "Review and provide personalized resolution.",
                        "priority": "medium"
                    }
                    db.escalate_case(case_id, "sentiment", forced_esc, "medium")
                    current_case = db.get_case(case_id)
                    conv_summary = ai.summarize_conversation(current_case["messages"])
                    sla_info = db.get_sla_status(db.get_case(case_id))
                    copilot = ai.get_copilot(current_case["messages"], forced_esc, sla_info)
                    db.update_case(case_id, copilot_suggestions=copilot, conversation_summary=conv_summary)
                    st.session_state.escalated = True
    st.rerun()


# ── Header ────────────────────────────────────────────────────────────────────
status_text = "✅ RESOLVED" if st.session_state.resolved else ("⚠️ ESCALATED TO OFFICER" if st.session_state.escalated else "🟡 ONGOING")
user_greeting = f"👤 {st.session_state.citizen_display}" if st.session_state.citizen_display not in ("Guest", "") else "👤 Guest"
st.markdown(f"""
<div class="civic-header">
    <div>
        <h1>🏛️ CivicAI — Citizen Support</h1>
        <p>Intelligent public service support with seamless AI-to-human escalation</p>
        <div class="case-id-badge">{("Case: " + st.session_state.case_id + " · " + status_text) if st.session_state.case_id else "Start typing to begin your case"}</div>
    </div>
    <div class="user-badge">{user_greeting}</div>
</div>
""", unsafe_allow_html=True)

if st.session_state.escalated:
    case_now = db.get_case(st.session_state.case_id)
    sla_now = db.get_sla_status(case_now) if case_now else {}
    sla_label_now = sla_now.get("label", "") if sla_now else ""
    sla_part = f"<br><strong>{sla_label_now}</strong>" if sla_label_now else ""
    st.markdown(f"""
    <div class="escalation-notice">
        <h4>⚠️ Your case has been escalated to a human officer</h4>
        <p>A government officer will review your case shortly. You won't need to repeat anything.{sla_part}</p>
    </div>
    """, unsafe_allow_html=True)


# ── Scenario Bubbles ──────────────────────────────────────────────────────────
SCENARIOS = [
    {"label": "📋 Income Certificate",    "text": "What documents are needed to apply for an income certificate?"},
    {"label": "🪪 Driving License Renewal","text": "How do I renew my driving license? What is the process?"},
    {"label": "💧 Water Supply Issue",    "text": "There's no water supply in my area for the past 3 days."},
    {"label": "🕳️ Road Pothole",          "text": "There's a dangerous pothole on MG Road near Civil Hospital."},
    {"label": "🔦 Street Light Out",      "text": "Street lights have been off on our entire block for a week."},
    {"label": "🏠 Property Tax Query",    "text": "How do I check my property tax dues and where do I pay them?"},
    {"label": "⚠️ Gas Leak Emergency",    "text": "Emergency! There's a gas leak near my area, very strong smell!"},
    {"label": "🌊 Sewage Overflow",       "text": "Sewage is overflowing on our street, it's a health hazard!"},
]

if not st.session_state.resolved and not st.session_state.escalated:
    st.markdown('<div class="scenario-label">💡 Quick Scenarios — click to pre-fill the message box</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    for i, s in enumerate(SCENARIOS):
        with cols[i % 4]:
            if st.button(s["label"], key=f"bubble_{i}", use_container_width=True):
                st.session_state.prefill_input = s["text"]
                st.rerun()
    st.markdown("")


# ── Chat window ───────────────────────────────────────────────────────────────
chat_html = '<div class="chat-wrap">'
for msg in all_messages:
    role    = msg["role"]
    content = msg["content"].replace("\n", "<br>")
    ts      = msg.get("timestamp", "")
    label   = msg.get("sender_label", "")
    if role == "user":
        chat_html += f'<div class="msg-user-wrap"><div class="msg-label" style="text-align:right">👤 You · {ts}</div><div class="msg-user">{content}</div></div>'
    elif role == "officer":
        chat_html += f'<div class="msg-bot-wrap"><div class="msg-label">🏛️ Officer {label} · {ts}</div><div class="msg-officer">{content}</div></div>'
    else:
        chat_html += f'<div class="msg-bot-wrap"><div class="msg-label">🤖 CivicAI · {ts}</div><div class="msg-bot">{content}</div></div>'
chat_html += '</div>'
st.markdown(chat_html, unsafe_allow_html=True)


# ── Input form ────────────────────────────────────────────────────────────────
if st.session_state.resolved:
    st.success("✅ Your case has been resolved! Start a new chat from the sidebar for a new query.")
    if st.session_state.citizen_username:
        st.info("💡 You can view all your past cases under **My Past Cases** in the sidebar.")
elif not st.session_state.get("api_configured"):
    st.error("❌ AI is offline. Please set GEMINI_API_KEY in the .env file and restart.")
else:
    prefill = st.session_state.get("prefill_input", "")
    with st.form("citizen_form", clear_on_submit=True):
        col_inp, col_btn = st.columns([5, 1])
        with col_inp:
            user_input = st.text_input(
                "msg", label_visibility="collapsed",
                placeholder="Type your message here...",
                value=prefill,
            )
        with col_btn:
            send = st.form_submit_button("Send →", use_container_width=True)
    if send and user_input.strip():
        st.session_state.prefill_input = ""
        process_message(user_input.strip())