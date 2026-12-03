import sqlite3
import pandas as pd
import streamlit as st
from admin_audit import render_audit_tab, render_users_tab
from admin_inventory import render_inventory_tab, render_purchases_tab
from admin_menu import render_menu_tab

DB_PATH = "prj_coffeeshop.db"


def get_conn():
  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.execute("PRAGMA foreign_keys = ON")
  return conn


def log_activity(user_id, activity, description=""):
  with get_conn() as conn:
    conn.execute(
        "INSERT INTO activity_logs (user_id, activity, description) VALUES (?,"
        " ?, ?)",
        (user_id, activity, description),
    )


def show_admin_dashboard(current_user_id):
  st.markdown("## ☕ Café Admin Command Center")
  st.caption(
      "Monitor daily revenue, track ingredient stock levels, verify staff, and"
      " manage your menu."
  )

  with get_conn() as conn:
    total_sales = conn.execute(
        "SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE status ="
        " 'Completed'"
    ).fetchone()[0]
    total_orders = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE status = 'Completed'"
    ).fetchone()[0]
    total_waste = conn.execute(
        "SELECT COALESCE(SUM(estimated_cost), 0) FROM waste_logs"
    ).fetchone()[0]
    low_stock = conn.execute(
        "SELECT ingredient_name, quantity, unit, minimum_stock FROM ingredients"
        " WHERE quantity <= minimum_stock"
    ).fetchall()
    pending_count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE status = 'pending'"
    ).fetchone()[0]

  net_revenue = total_sales - total_waste

  m1, m2, m3, m4 = st.columns(4)
  with m1.container(border=True):
    st.metric("Gross Revenue", f"₱{total_sales:,.2f}")
  with m2.container(border=True):
    st.metric(
        "Net After Waste",
        f"₱{net_revenue:,.2f}",
        delta=f"-₱{total_waste:,.2f} waste" if total_waste > 0 else "No waste",
    )
  with m3.container(border=True):
    st.metric("Completed Orders", f"{total_orders}")
  with m4.container(border=True):
    st.metric(
        "Low Stock Alerts",
        f"{len(low_stock)}",
        delta="Needs restock" if low_stock else "All good",
        delta_color="inverse",
    )

  if low_stock:
    alert_items = ", ".join([f"**{n}** ({q} {u})" for n, q, u, _ in low_stock])
    st.error(f"🚨 **Restock Needed:** {alert_items}")

  if pending_count > 0:
    st.warning(
        f"🔔 **{pending_count} staff account(s)** waiting for verification in"
        " **Staff Accounts**."
    )

  st.divider()

  tab_overview, tab_menu, tab_inv, tab_purch, tab_waste, tab_users = st.tabs([
      "📊 Analytics & Overview",
      "📋 Menu & Recipes",
      "📦 Ingredients",
      "🚚 Suppliers & Restock",
      "🗑️ Waste & Audit Logs",
      f"👥 Staff Accounts ({pending_count})"
      if pending_count
      else "👥 Staff Accounts",
  ])

  with tab_overview:
    c_chart1, c_chart2 = st.columns(2)
    with c_chart1.container(border=True):
      st.markdown("#### 💳 Sales by Payment Method")
      with get_conn() as conn:
        pay_data = conn.execute(
            "SELECT payment_method, SUM(total_amount) FROM orders WHERE status ="
            " 'Completed' GROUP BY payment_method"
        ).fetchall()
      if pay_data:
        df_pay = pd.DataFrame(
            pay_data, columns=["Method", "Total (₱)"]
        ).set_index("Method")
        st.bar_chart(df_pay, color="#6F4E37")
      else:
        st.info("No completed sales yet to chart.")

    with c_chart2.container(border=True):
      st.markdown("#### 🥛 Ingredient Stock Levels")
      with get_conn() as conn:
        stock_data = conn.execute(
            "SELECT ingredient_name, quantity FROM ingredients LIMIT 10"
        ).fetchall()
      if stock_data:
        df_stock = pd.DataFrame(
            stock_data, columns=["Ingredient", "Quantity"]
        ).set_index("Ingredient")
        st.bar_chart(df_stock, color="#A67B5B")
      else:
        st.info("Add ingredients to view stock charts.")

    with st.container(border=True):
      st.markdown("#### 🧾 Recent Transactions")
      with get_conn() as conn:
        recent_tx = conn.execute("""
                    SELECT o.order_id, u.firstname, o.order_date, o.total_amount, o.payment_method, o.status
                    FROM orders o
                    JOIN users u ON o.cashier_id = u.user_id
                    ORDER BY o.order_id DESC LIMIT 10
                """).fetchall()
      if recent_tx:
        df_tx = pd.DataFrame(
            recent_tx,
            columns=[
                "Order #",
                "Cashier",
                "Date",
                "Total (₱)",
                "Payment",
                "Status",
            ],
        )
        st.dataframe(df_tx, use_container_width=True, hide_index=True)
      else:
        st.info("No orders recorded yet.")

  with tab_menu:
    render_menu_tab(current_user_id, get_conn, log_activity)
  with tab_inv:
    render_inventory_tab(current_user_id, get_conn, log_activity)
  with tab_purch:
    render_purchases_tab(current_user_id, get_conn, log_activity)
  with tab_waste:
    render_audit_tab(current_user_id, get_conn, log_activity)
  with tab_users:
    render_users_tab(current_user_id, get_conn, log_activity)
