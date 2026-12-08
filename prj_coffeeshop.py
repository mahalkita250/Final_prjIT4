import base64
from pathlib import Path
import streamlit as st
from database import get_connection, init_db
from login import show_login
from admin import show_admin_dashboard
from pos import render_pos_terminal

st.set_page_config(page_title="Calm Brew", page_icon="☕", layout="wide", initial_sidebar_state="collapsed")
init_db()
st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("page", "HOME")
st.session_state.setdefault("cart", {})

# Read navigation links from the URL.
nav = st.query_params.get("nav")
if nav:
    if nav == "logout":
        for key in ("logged_in", "user_id", "username", "role", "cart", "last_receipt"):
            st.session_state.pop(key, None)
        st.session_state["logged_in"] = False
        st.session_state["page"] = "HOME"
    else:
        st.session_state["page"] = nav.upper()
    st.query_params.clear()
    st.rerun()


def load_design():
    css_file = Path(__file__).parent / "style.css"
    css = css_file.read_text(encoding="utf-8") if css_file.exists() else ""
    if st.session_state["page"] != "LOGIN":
        css += "\n.stApp { background-color: #ffe4c4 !important; }"
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def show_navbar():
    logo_path = Path(__file__).parent / "static" / "loggo.jpg"
    if logo_path.exists():
        encoded = base64.b64encode(logo_path.read_bytes()).decode()
        logo = f'<a href="?nav=home" target="_self"><img src="data:image/jpeg;base64,{encoded}" class="brand-logo"></a>'
    else:
        logo = '<a href="?nav=home" target="_self" class="brand-name">☕ CALM BREW</a>'

    if st.session_state["logged_in"]:
        links = (
            '<div class="nav-links"><a href="?nav=dashboard" target="_self">Dashboard</a>'
            '<a href="?nav=logout" target="_self">Log Out</a></div>'
        )
    else:
        links = '<a href="?nav=login" target="_self" class="nav-login">Log In</a>'
    st.markdown(f'<nav class="navbar">{logo}{links}</nav>', unsafe_allow_html=True)


def show_home():
    st.markdown('<div class="hero"><p class="eyebrow">FRESHLY BREWED • MADE WITH CARE</p><h1>Welcome to Calm Brew ☕</h1><p>Your cozy place for coffee, good conversations, and little treats.</p></div>', unsafe_allow_html=True)
    with get_connection() as conn:
        categories = conn.execute("SELECT category_name FROM categories ORDER BY category_name").fetchall()
        products = conn.execute("""
            SELECT p.product_name, p.description, p.price, c.category_name
            FROM products p JOIN categories c ON c.category_id=p.category_id
            WHERE p.availability='Available'
            ORDER BY c.category_name, p.product_name
        """).fetchall()

    names = ["All"] + [r["category_name"] for r in categories]
    selected = st.pills("Browse by category", names, default="All")
    search = st.text_input("Search menu", placeholder="Type a coffee or product name...")
    shown = [p for p in products if (selected == "All" or p["category_name"] == selected)
             and search.lower() in p["product_name"].lower()]
    if not shown:
        st.info("No products to show yet. Please check back soon.")
        return
    cols = st.columns(3)
    for i, p in enumerate(shown):
        with cols[i % 3]:
            with st.container(border=True):
                st.caption(p["category_name"].upper())
                st.subheader(p["product_name"])
                if p["description"]:
                    st.write(p["description"])
                st.markdown(f"### ₱{p['price']:,.2f}")


load_design()
show_navbar()
page = st.session_state["page"]

if page == "LOGIN" and not st.session_state["logged_in"]:
    if st.button("← Back to Home"):
        st.session_state["page"] = "HOME"
        st.rerun()
    show_login()
elif page == "DASHBOARD" and st.session_state["logged_in"]:
    if st.button("← Back to Storefront"):
        st.session_state["page"] = "HOME"
        st.rerun()
    user_id = st.session_state.get("user_id")
    if st.session_state.get("role") == "admin":
        show_admin_dashboard(user_id)
    else:
        render_pos_terminal(user_id, get_connection)
else:
    show_home()
