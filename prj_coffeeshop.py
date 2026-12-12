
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
        conn.execute(
            "ALTER TABLE products ADD COLUMN image_url TEXT DEFAULT ''"
        )
    except sqlite3.OperationalError:
        pass


# ============================================================================
# 2. SESSION STATE INITIALIZATION
# ============================================================================

st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("page", "HOME")
st.session_state.setdefault("cart", {})


# ============================================================================
# 3. LOGOUT FUNCTION
# ============================================================================

def logout():

    keys_to_clear = [
        "logged_in",
        "user_id",
        "username",
        "role",
        "cart",
        "last_receipt",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)

    st.session_state["logged_in"] = False
    st.session_state["page"] = "HOME"

    st.rerun()


# ============================================================================
# 4. LOAD CSS
# ============================================================================

def _load_stylesheet():

    css_file = Path(__file__).parent / "style.css"

    css = (
        css_file.read_text(encoding="utf-8")
        if css_file.exists()
        else ""
    )

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


# ============================================================================
# 5. NAVIGATION BAR
# ============================================================================

def _render_navbar():

    logo_path = Path(__file__).parent / "static" / "loggo.jpg"

    if logo_path.exists():

        encoded = base64.b64encode(
            logo_path.read_bytes()
        ).decode()

        logo_html = (
            f'<img src="data:image/jpeg;base64,{encoded}" '
            f'class="brand-logo">'
        )

    else:

        logo_html = (
            '<span class="brand-name">☕ CALM BREW POS</span>'
        )

    # NAVBAR LAYOUT
    col1, col2, col3, col4 = st.columns(
        [6, 1.2, 1.2, 1],
        vertical_alignment="center"
    )

    with col1:

        st.markdown(
            logo_html,
            unsafe_allow_html=True
        )

    if st.session_state.get("logged_in", False):

        # USER ROLE
        with col2:

            role_label = st.session_state.get(
                "role", "Cashier"
            ).capitalize()

            st.markdown(
                f'<span class="cashier-badge">{role_label}</span>',
                unsafe_allow_html=True
            )

        # DASHBOARD BUTTON
        with col3:

            if st.button(
                "Dashboard",
                key="navbar_dashboard",
                use_container_width=True
            ):

                st.session_state["page"] = "DASHBOARD"
                st.rerun()

        # LOGOUT BUTTON
        with col4:

            if st.button(
                "Log Out",
                key="navbar_logout",
                use_container_width=True
            ):

                logout()

    else:

        # LOGIN BUTTON
        with col4:

            if st.button(
                "Log In",
                key="navbar_login",
                use_container_width=True
            ):

                st.session_state["page"] = "LOGIN"
                st.rerun()


# ============================================================================
# 6. MAIN APPLICATION ROUTER
# ============================================================================

def main():

    _load_stylesheet()

    _render_navbar()

    page = st.session_state.get("page", "HOME")

    user_id = st.session_state.get("user_id")

    logged_in = st.session_state.get("logged_in", False)

    # ========================================================================
    # LOGIN PAGE
    # ========================================================================

    if page == "LOGIN" and not logged_in:

        if st.button("← Back to POS"):

            st.session_state["page"] = "HOME"
            st.rerun()

        show_login()

    # ========================================================================
    # ADMIN DASHBOARD / CASHIER DASHBOARD
    # ========================================================================

    elif page == "DASHBOARD" and logged_in:

        if st.button("← Back to POS"):

            st.session_state["page"] = "HOME"
            st.rerun()

        if st.session_state.get("role") == "admin":

            show_admin_dashboard(user_id)

        else:

            render_pos_terminal(
                user_id,
                get_connection
            )

    # ========================================================================
    # HOME / POS TERMINAL
    # ========================================================================

    else:

        render_pos_terminal(
            user_id,
            get_connection
        )


# ============================================================================
# 7. RUN APPLICATION
# ============================================================================

if __name__ == "__main__":

    main()
