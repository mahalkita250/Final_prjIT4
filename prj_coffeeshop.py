import base64
from admin import show_admin_dashboard
from database import get_connection, init_db
from login import show_login
import streamlit as st

st.set_page_config(page_title="Calm Brew", layout="wide")
init_db()

# --- SESSION STATE SETUP ---
if "logged_in" not in st.session_state:
  st.session_state["logged_in"] = False
if "page" not in st.session_state:
  st.session_state["page"] = "HOME"


# --- LOAD LOCAL GIF BACKGROUND ---
def get_base64_gif(gif_path):
  try:
    with open(gif_path, "rb") as f:
      return base64.b64encode(f.read()).decode()
  except FileNotFoundError:
    return None


gif_base64 = get_base64_gif("static/bg_img.gif")
gif_url = f"data:image/gif;base64,{gif_base64}" if gif_base64 else ""

# --- CUSTOM CSS: GIF BACKGROUND & EXPANDABLE SIDEBAR LAYOUT ---
st.markdown(
    f"""
    <style>
    /* Full-screen animated GIF with dark overlay */
    .stApp {{
        background: linear-gradient(rgba(0, 0, 0, 0.55), rgba(0, 0, 0, 0.65)), url("{gif_url}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    header[data-testid="stHeader"] {{
        background: transparent !important;
    }}
    section[data-testid="stSidebar"] {{
        background-color: rgba(15, 12, 10, 0.72) !important;
    }}

    /* Remove borders and boxes from sidebar expanders (SHOP, EVENTS) */
    section[data-testid="stSidebar"] details {{
        border: none !important;
        background: transparent !important;
        margin-bottom: 4px !important;
    }}
    section[data-testid="stSidebar"] summary {{
        padding: 8px 4px !important;
        font-weight: 600 !important;
        letter-spacing: 1px !important;
        font-size: 14px !important;
    }}
    section[data-testid="stSidebar"] summary:hover {{
        background: transparent !important;
        opacity: 0.85;
    }}

    /* Indent the sub-items inside the dropdown (ALL, COFFEE, COLLECTIBLES) */
    section[data-testid="stSidebar"] details div[data-testid="stExpanderDetails"] {{
        padding-left: 22px !important;
        padding-top: 2px !important;
        padding-bottom: 6px !important;
    }}

    /* Make all sidebar buttons look like clean borderless text links */
    section[data-testid="stSidebar"] .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 6px 4px !important;
        justify-content: flex-start !important;
        font-weight: 600 !important;
        letter-spacing: 1px !important;
        font-size: 14px !important;
    }}
    section[data-testid="stSidebar"] .stButton > button:hover {{
        background: transparent !important;
        text-decoration: underline !important;
        text-underline-offset: 6px !important;
        text-decoration-thickness: 2px !important;
    }}

    /* Subtle dark glass card background for content containers over the GIF */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: rgba(15, 12, 10, 0.68);
        backdrop-filter: blur(6px);
        border-radius: 14px;
    }}
    </style>
""",
    unsafe_allow_html=True,
)


# --- HELPER: RENDER LIVE MENU FROM DATABASE ---
def render_shop_items(category_filter=None):
  with get_connection() as conn:
    if category_filter:
      rows = conn.execute(
          """
                SELECT p.product_name, p.description, p.price, c.category_name
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
                WHERE p.availability = 'Available' AND UPPER(c.category_name) LIKE ?
                ORDER BY p.product_name ASC
                """,
          (f"%{category_filter.upper()}%",),
      ).fetchall()
    else:
      rows = conn.execute("""
                SELECT p.product_name, p.description, p.price, c.category_name
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
                WHERE p.availability = 'Available'
                ORDER BY c.category_name ASC, p.product_name ASC
                """).fetchall()

  if not rows:
    st.info(
        "No items listed in this category yet. Admins can add products inside"
        " the Dashboard."
    )
    return

  cols = st.columns(3)
  for i, (pname, pdesc, pprice, cname) in enumerate(rows):
    with cols[i % 3].container(border=True):
      st.caption(cname.upper())
      st.markdown(f"#### {pname}")
      if pdesc:
        st.write(pdesc)
      st.markdown(f"**₱{pprice:,.2f}**")


# --- EXPANDABLE SIDEBAR NAVIGATION ---
with st.sidebar:
  st.image("static/loggo.jpg", width=85)
  st.write("")

  if st.button("HOME"):
    st.session_state["page"] = "HOME"

  # Expandable SHOP section
  with st.expander("BROWSE", expanded=True):
    if st.button("ALL"):
      st.session_state["page"] = "ALL"
    if st.button("COFFEE"):
      st.session_state["page"] = "COFFEE"
    if st.button("COLLECTIBLES"):
      st.session_state["page"] = "COLLECTIBLES"


 
  # Expandable EVENTS section
  with st.expander("EVENTS", expanded=False):
    if st.button("UPCOMING"):
      st.session_state["page"] = "EVENTS"
    if st.button("PRIVATE EVENTS"):
      st.session_state["page"] = "PRIVATE_EVENTS"

  if st.button("ABOUT"):
    st.session_state["page"] = "ABOUT"

  st.divider()

  # Member Log In / Dashboard / Log Out links
  if not st.session_state["logged_in"]:
    if st.button("LOG IN"):
      st.session_state["page"] = "LOGIN"
  else:
    role_badge = st.session_state.get("role", "staff").upper()
    st.caption(
        f"Logged in: **{st.session_state['username']}** (`{role_badge}`)"
    )
    if st.button("DASHBOARD"):
      st.session_state["page"] = "DASHBOARD"
    if st.button("LOG OUT"):
      st.session_state["logged_in"] = False
      st.session_state["page"] = "HOME"
      st.rerun()

# --- PAGE ROUTING ---
page = st.session_state["page"]

if page == "LOGIN" and not st.session_state["logged_in"]:
  show_login()

elif page == "DASHBOARD" and st.session_state["logged_in"]:
  user_id = st.session_state.get("user_id", 1)
  if st.session_state.get("role") == "admin":
    show_admin_dashboard(user_id)
  else:
    st.markdown("## 🧾 Staff Order Counter")
    st.caption(
        f"Cashier: **{st.session_state['username']}** · Staff view (Menu"
        " editing restricted to Admins)"
    )

    with get_connection() as conn:
      avail_prods = conn.execute(
          "SELECT product_id, product_name, price FROM products WHERE"
          " availability = 'Available'"
      ).fetchall()

    if not avail_prods:
      st.info(
          "No available products in the database yet. Ask an Admin to add"
          " menu items."
      )
    else:
      with st.container(border=True):
        prod_map = {
            f"{name} — ₱{price:,.2f}": (pid, name, price)
            for pid, name, price in avail_prods
        }
        sel_item = st.selectbox("Select Product", list(prod_map.keys()))
        qty = st.number_input("Quantity", min_value=1, value=1, step=1)
        discount = st.number_input("Discount (₱)", min_value=0.0, value=0.0)
        pay_method = st.selectbox("Payment Method", ["Cash", "GCash", "Card"])

        pid, pname, unit_price = prod_map[sel_item]
        subtotal = unit_price * qty
        total = max(0.0, subtotal - discount)
        st.markdown(f"### Total: ₱{total:,.2f}")

        cash_received = st.number_input(
            "Amount Received (₱)", min_value=0.0, value=float(total)
        )
        change = max(0.0, cash_received - total)
        st.caption(f"Change Due: **₱{change:,.2f}**")

        if st.button("Complete Order", type="primary"):
          if cash_received < total:
            st.error("Amount received cannot be less than total.")
          else:
            with get_connection() as conn:
              cur = conn.execute(
                  """
                                INSERT INTO orders (cashier_id, subtotal, discount, total_amount, amount_received, change_amount, payment_method, status)
                                VALUES (?, ?, ?, ?, ?, ?, ?, 'Completed')
                                """,
                  (
                      user_id,
                      subtotal,
                      discount,
                      total,
                      cash_received,
                      change,
                      pay_method,
                  ),
              )
              order_id = cur.lastrowid
              conn.execute(
                  """
                                INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal)
                                VALUES (?, ?, ?, ?, ?)
                                """,
                  (order_id, pid, qty, unit_price, subtotal),
              )
              recipe = conn.execute(
                  "SELECT ingredient_id, quantity_used FROM recipe_items WHERE"
                  " product_id = ?",
                  (pid,),
              ).fetchall()
              for ing_id, q_used in recipe:
                conn.execute(
                    "UPDATE ingredients SET quantity = MAX(0, quantity - ?),"
                    " updated_at = CURRENT_TIMESTAMP WHERE ingredient_id = ?",
                    (q_used * qty, ing_id),
                )
              conn.execute(
                  "INSERT INTO activity_logs (user_id, activity, description)"
                  " VALUES (?, ?, ?)",
                  (
                      user_id,
                      "Processed Order",
                      f"Order #{order_id}: {qty}x {pname} (₱{total:,.2f})",
                  ),
              )
            st.success(
                f"✅ Order #{order_id} completed! Change: ₱{change:,.2f}"
            )
            st.rerun()
elif page == "ALL":
  st.title("☕ Shop — All Items")
  render_shop_items()

elif page == "COFFEE":
  st.title("☕ Shop — Coffee")
  render_shop_items(category_filter="Coffee")

elif page == "COLLECTIBLES":
  st.title("🏺 Shop — Collectibles")
  render_shop_items(category_filter="Collectibles")

elif page == "CAFE":
  st.title("☕ Café & Bar")
  with st.container(border=True):
    st.markdown("#### Visit Our Space")
    st.write(
        "Enjoy freshly brewed specialty coffee, handcrafted espresso drinks,"
        " and baked goods in a calm creative environment."
    )
    st.write("🕒 **Hours:** Mon–Sun · 8:00 AM – 8:00 PM")

elif page == "EVENTS":
  st.title("📅 Upcoming Events")
  with st.container(border=True):
    st.markdown("#### Weekend Pour-Over & Latte Art Sessions")
    st.write(
        "Join our baristas every Saturday afternoon for hands-on tasting and"
        " brewing workshops."
    )

elif page == "PRIVATE_EVENTS":
  st.title("🥂 Private Events")
  with st.container(border=True):
    st.markdown("#### Book Calm Brew for Gatherings")
    st.write(
        "Host intimate creative workshops, pop-ups, or private celebrations"
        " with custom coffee bar packages."
    )

elif page == "ABOUT":
  st.title("🌿 About Calm Brew")
  with st.container(border=True):
    st.write(
        "Crafted for coffee lovers and creative minds—combining specialty"
        " beans, thoughtful spaces, and community."
    )

else:
  # --- DEFAULT LANDING HOME PAGE ---
  st.title("☕ Welcome to Calm Brew")
  st.write("Browse our menu and store info below. Anyone can view this page.")
  st.subheader("Our Menu")
  render_shop_items()
