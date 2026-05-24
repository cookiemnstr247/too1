import streamlit as st
import time
import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Audit CRM",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #0f1117; }
    [data-testid="stSidebar"] { background-color: #1a1d27; }
    .main-title { font-size: 2.4rem; font-weight: 700; color: #ffffff; margin-bottom: 0; }
    .sub-title { font-size: 1rem; color: #8b8fa8; margin-bottom: 2rem; }
    .metric-card {
        background: #1a1d27; border: 1px solid #2a2d3e;
        border-radius: 12px; padding: 1.2rem 1.5rem; margin-bottom: 1rem;
    }
    .metric-value { font-size: 2rem; font-weight: 700; color: #ffffff; }
    .metric-label { font-size: 0.8rem; color: #8b8fa8; text-transform: uppercase; letter-spacing: 0.08em; }
    div[data-testid="stTextInput"] input {
        background: #1a1d27; border: 1px solid #2a2d3e; color: #ffffff; border-radius: 8px;
    }
    div.stButton > button {
        background: #4f6ef7; color: white; border: none;
        border-radius: 8px; padding: 0.5rem 1.5rem; font-weight: 500;
    }
    div.stButton > button:hover { background: #3d5ce0; }
</style>
""", unsafe_allow_html=True)

# Session state init
if "user" not in st.session_state:
    st.session_state.user = None
if "token" not in st.session_state:
    st.session_state.token = None
if "last_activity" not in st.session_state:
    st.session_state.last_activity = time.time()

# Enhancement 013: 60 minute session timeout
SESSION_TIMEOUT = 60 * 60
if st.session_state.user is not None:
    elapsed = time.time() - st.session_state.last_activity
    if elapsed > SESSION_TIMEOUT:
        st.session_state.user = None
        st.session_state.token = None
        st.warning("Your session has expired. Please sign in again.")
    else:
        st.session_state.last_activity = time.time()


def api_headers():
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


# ── Login screen ─────────────────────────────────────────────────────────────
if st.session_state.user is None:
    st.markdown('<p class="main-title">Internal Audit CRM</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Stakeholder relationship management for internal audit teams</p>', unsafe_allow_html=True)
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        st.markdown("#### Sign in")
        email = st.text_input("Your work email", placeholder="name@company.com")
        password = st.text_input("Password", type="password", placeholder="Enter your password")

        if st.button("Continue", use_container_width=True):
            if email and password:
                try:
                    resp = requests.post(
                        f"{API_BASE}/auth/login",
                        json={"email": email.lower().strip(), "password": password}
                    )
                    resp.raise_for_status()
                    result = resp.json()
                    st.session_state.user = result["user"]
                    st.session_state.token = result["token"]
                    st.session_state.last_activity = time.time()
                    st.rerun()
                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 401:
                        st.error("Invalid email or password.")
                    else:
                        st.error(f"Login failed: {e}")
                except Exception as e:
                    st.error(f"Login failed: {e}")
            else:
                st.error("Please enter both email and password.")

    st.markdown("---")
    st.caption("First time signing in? Your default password is your employee ID.")

# ── Force password change ─────────────────────────────────────────────────────
elif st.session_state.user.get("must_change_password"):
    user = st.session_state.user
    st.markdown('<p class="main-title">Change your password</p>', unsafe_allow_html=True)
    st.warning("You must set a new password before continuing.")

    cur = st.text_input("Current password", type="password")
    new1 = st.text_input("New password", type="password")
    new2 = st.text_input("Confirm new password", type="password")

    if st.button("Set password"):
        if new1 != new2:
            st.error("Passwords do not match.")
        elif len(new1) < 8:
            st.error("Password must be at least 8 characters.")
        else:
            try:
                resp = requests.post(
                    f"{API_BASE}/auth/change-password",
                    json={
                        "user_id": user["id"],
                        "current_password": cur,
                        "new_password": new1
                    },
                    headers=api_headers()
                )
                resp.raise_for_status()
                st.session_state.user["must_change_password"] = False
                st.success("Password changed.")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

# ── Main app ──────────────────────────────────────────────────────────────────
else:
    user = st.session_state.user

    st.sidebar.markdown(f"**{user['full_name']}**")
    st.sidebar.markdown(f"*{user.get('team', '')}*")
    st.sidebar.markdown("---")

    pages = ["My Dashboard", "Department Coverage", "Org Coverage", "Org Browser", "Tasks"]
    if user.get("is_admin"):
        pages.append("Admin")

    page = st.sidebar.radio("Navigate", pages)

    if st.sidebar.button("Sign out"):
        try:
            requests.post(
                f"{API_BASE}/auth/logout",
                json={"token": st.session_state.token},
                headers=api_headers()
            )
        except Exception:
            pass
        st.session_state.user = None
        st.session_state.token = None
        st.rerun()

    # Import pages here so PYTHONPATH is already set by the time they load
    if page == "My Dashboard":
        from pages.dashboard import render
        render(user)
    elif page == "Department Coverage":
        from pages.dept_coverage import render
        render(user)
    elif page == "Org Coverage":
        from pages.org_coverage import render
        render(user)
    elif page == "Org Browser":
        from pages.org_browser import render
        render(user)
    elif page == "Tasks":
        from pages.tasks import render
        render(user)
    elif page == "Admin":
        from pages.admin import render
        render(user)