import base64
from pathlib import Path
import sqlite3
import streamlit as st
from admin import show_admin_dashboard
from database import get_connection, init_db
from login import show_login
from pos import render_pos_terminal


# ============================================================================
# 1. PAGE CONFIG & DATABASE INITIALIZATION
# ============================================================================
st.set_page_config(
    page_title="Calm Brew POS",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="collapsed",
)
init_db()

# Ensure image_url column exists on existing databases
with get_connection() as conn:
    try:
        conn.execute("ALTER TABLE products ADD COLUMN image_url TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass

st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("page", "HOME")
st.session_state.setdefault("cart", {})


# ============================================================================
# 2. NAVIGATION & ROUTING HELPERS
# ============================================================================
def _handle_url_navigation():
    """Handles navigation query parameters (home, login, dashboard, logout)."""
    nav = st.query_params.get("nav")
    if not nav:
        return

    if nav == "logout":
        for key in ("logged_in", "user_id", "username", "role", "cart", "last_receipt"):
            st.session_state.pop(key, None)
        st.session_state["logged_in"] = False
        st.session_state["page"] = "HOME"
    else:
        st.session_state["page"] = nav.upper()

    st.query_params.clear()
    st.rerun()


def _load_stylesheet():
    """Loads style.css into the Streamlit app."""
    css_file = Path(__file__).parent / "style.css"
    css = css_file.read_text(encoding="utf-8") if css_file.exists() else ""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _render_navbar():
    """Renders the top navigation bar with logo, role badge, and auth links."""
    logo_path = Path(__file__).parent / "static" / "loggo.jpg"
    if logo_path.exists():
        encoded = base64.b64encode(logo_path.read_bytes()).decode()
        logo_html = (
            f'<a href="?nav=home" target="_self">'
            f'<img src="data:image/jpeg;base64,{encoded}" class="brand-logo">'
            f"</a>"
        )
    else:
        logo_html = '<a href="?nav=home" target="_self" class="brand-name">☕ CALM BREW POS</a>'

    role_label = st.session_state.get("role", "Cashier").capitalize()

    if st.session_state["logged_in"]:
        nav_actions = (
            f'<div class="nav-links" style="display:flex; align-items:center; gap:14px;">'
            f'<span class="cashier-badge">{role_label}</span>'
            f'<a href="?nav=dashboard" target="_self">Dashboard</a>'
            f'<a href="?nav=logout" target="_self">Log Out</a>'
            f"</div>"
        )
    else:
        nav_actions = (
            '<div style="display:flex; align-items:center; gap:12px;">'
            '<span class="cashier-badge">Cashier</span>'
            '<a href="?nav=login" target="_self" class="nav-icon" title="Log In">'
            '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
            '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="9" r="3"/>'
            '<path d="M6.168 18.849A4 4 0 0 1 10 16h4a4 4 0 0 1 3.834 2.855"/>'
            "</svg></a></div>"
        )

    st.markdown(f'<nav class="navbar">{logo_html}{nav_actions}</nav>', unsafe_allow_html=True)


# ============================================================================
# 3. MAIN APPLICATION ROUTER
# ============================================================================
def main():
    _handle_url_navigation()
    _load_stylesheet()
    _render_navbar()

    page = st.session_state["page"]
    user_id = st.session_state.get("user_id")

    if page == "LOGIN" and not st.session_state["logged_in"]:
        if st.button("← Back to POS"):
            st.session_state["page"] = "HOME"
            st.rerun()
        show_login()

    elif page == "DASHBOARD" and st.session_state["logged_in"]:
        if st.button("← Back to POS"):
            st.session_state["page"] = "HOME"
            st.rerun()

        if st.session_state.get("role") == "admin":
            show_admin_dashboard(user_id)
        else:
            render_pos_terminal(user_id, get_connection)

    else:
        render_pos_terminal(user_id, get_connection)


if __name__ == "__main__":
    main()
