import base64
from pathlib import Path
import sqlite3
import streamlit as st
from admin import show_admin_dashboard
from database import get_connection, init_db
from login import show_login
from pos import render_pos_terminal

st.set_page_config(page_title="Calm Brew", page_icon="☕", layout="wide", initial_sidebar_state="collapsed")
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

# Read navigation links from the URL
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
        links = (
            '<a href="?nav=login" target="_self" class="nav-icon" title="Log In">'
            '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
            '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="9" r="3"/>'
            '<path d="M6.168 18.849A4 4 0 0 1 10 16h4a4 4 0 0 1 3.834 2.855"/>'
            '</svg></a>'
        )
    st.markdown(f'<nav class="navbar">{logo}{links}</nav>', unsafe_allow_html=True)


def _get_product_img_src(img_path):
    if not img_path:
        return ""
    if img_path.startswith(("http://", "https://")):
        return img_path
    file_path = Path(__file__).parent / img_path
    if file_path.exists():
        ext = file_path.suffix.lstrip(".").lower() or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b64 = base64.b64encode(file_path.read_bytes()).decode()
        return f"data:image/{ext};base64,{b64}"
    return ""


def show_home():
    st.markdown(
        '<div class="hero" style="text-align:center; margin-bottom:12px;">'
        '<p class="eyebrow" style="font-size:12px; font-weight:700; letter-spacing:1.5px; color:#8B4513;">FRESHLY BREWED • MADE WITH CARE</p>'
        '<h1 style="margin:4px 0 8px 0;">Welcome to Calm Brew ☕</h1>'
        '<p style="color:#5C4033;">Your cozy place for coffee, good conversations, and little treats.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    with get_connection() as conn:
        products = conn.execute("""
            SELECT p.product_name, p.description, p.price, c.category_name, COALESCE(p.image_url, '') AS image_url
            FROM products p
            JOIN categories c ON c.category_id = p.category_id
            WHERE p.availability = 'Available'
            ORDER BY c.category_name, p.product_name
        """).fetchall()

    if not products:
        st.info("No products to show yet. Please check back soon.")
        return

    cards_html = []
    for p in products:
        src = _get_product_img_src(p["image_url"])
        if src:
            img_block = (
                f'<img src="{src}" style="height:220px; width:auto; max-width:100%; '
                'border:2px solid #D4A373; border-radius:14px; margin:0 auto 14px auto; display:block;">'
            )
        else:
            img_block = (
                '<div style="width:220px; max-width:100%; height:220px; background:#F5EBE0; '
                'border:2px solid #D4A373; border-radius:14px; margin:0 auto 14px auto; '
                'display:flex; align-items:center; justify-content:center; font-size:40px; color:#8B4513;">☕</div>'
            )

        desc_html = (
            f'<p style="color:#5C4033; font-size:14px; line-height:1.45; margin:6px 0 14px 0;">{p["description"]}</p>'
            if p["description"]
            else '<div style="margin-bottom:14px;"></div>'
        )

        cards_html.append(
            f'<div style="background:#FFFDF9; border:1px solid #E6CCB2; border-radius:18px; '
            'padding:20px; width:290px; display:flex; flex-direction:column; justify-content:space-between; '
            'box-shadow:0 6px 18px rgba(44, 30, 22, 0.06); text-align:center;">'
            f'<div>{img_block}'
            f'<div style="font-size:11px; font-weight:700; letter-spacing:1.2px; color:#8B4513; text-transform:uppercase;">{p["category_name"]}</div>'
            f'<h3 style="margin:6px 0; font-size:20px; font-weight:800; color:#2C1E16;">{p["product_name"]}</h3>'
            f'{desc_html}</div>'
            f'<div style="font-size:20px; font-weight:800; color:#2C1E16; padding-top:10px; border-top:1px solid #F0E2D2;">₱{p["price"]:,.2f}</div>'
            '</div>'
        )

    st.markdown(
        '<div style="display:flex; flex-wrap:wrap; justify-content:center; gap:24px; margin-top:16px;">'
        + "".join(cards_html)
        + '</div>',
        unsafe_allow_html=True,
    )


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
