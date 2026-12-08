import pandas as pd
import streamlit as st


# ==============================================================================
# PART 1: INGREDIENT STOCK ADJUSTMENT & MOVEMENT HISTORY
# ==============================================================================
def render_stock_movements(user_id, get_conn):
  st.markdown("### 📦 Ingredient Stock & Movement History")

  with get_conn() as conn:
    ingredients = conn.execute(
        "SELECT ingredient_id, ingredient_name, quantity, unit FROM ingredients"
        " ORDER BY ingredient_name"
    ).fetchall()

  if not ingredients:
    st.info(
        "No ingredients added yet. Add ingredients in the Ingredients tab"
        " first."
    )
    return

  with st.container(border=True):
    st.markdown("#### 🔄 Record Stock Adjustment")
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1.6])
    ing_map = {
        f"{name} ({qty} {unit})": (iid, name, qty, unit)
        for iid, name, qty, unit in ingredients
    }

    selected_ing = c1.selectbox("Ingredient", list(ing_map.keys()))
    action = c2.selectbox("Action", ["Add Stock (+)", "Deduct Stock (-)"])
    amount = c3.number_input("Quantity", min_value=0.1, value=1.0, step=0.5)
    reason = c4.text_input(
        "Reason / Notes", placeholder="e.g., Restock, Spillage"
    )

    if st.button("Save Stock Movement", type="primary"):
      iid, name, current_qty, unit = ing_map[selected_ing]
      new_qty = (
          current_qty + amount
          if "Add" in action
          else max(0.0, current_qty - amount)
      )
      move_type = "IN" if "Add" in action else "OUT"

      with get_conn() as conn:
        conn.execute(
            "UPDATE ingredients SET quantity = ? WHERE ingredient_id = ?",
            (new_qty, iid),
        )
        conn.execute(
            """
                    INSERT INTO stock_movements (ingredient_id, movement_type, quantity, reason, user_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
            (iid, move_type, amount, reason or action, user_id),
        )
        conn.commit()
      st.success(f"Updated **{name}** to {new_qty} {unit}!")
      st.rerun()

  with st.container(border=True):
    st.markdown("#### 📜 Stock Movement History")
    with get_conn() as conn:
      history = conn.execute("""
                SELECT sm.movement_id, i.ingredient_name, sm.movement_type, sm.quantity, i.unit, sm.reason, sm.created_at
                FROM stock_movements sm
                JOIN ingredients i ON sm.ingredient_id = i.ingredient_id
                ORDER BY sm.movement_id DESC LIMIT 20
                """).fetchall()

    if history:
      df_hist = pd.DataFrame(
          history,
          columns=[
              "ID",
              "Ingredient",
              "Type",
              "Qty",
              "Unit",
              "Reason",
              "Date",
          ],
      )
      st.dataframe(df_hist, use_container_width=True, hide_index=True)
    else:
      st.info("No stock movements recorded yet.")


# ==============================================================================
# PART 2: SALES & FINANCIAL REPORTS (DAILY, MONTHLY, CASHIER PERFORMANCE)
# ==============================================================================
def render_financial_reports(get_conn):
  st.markdown("### 📈 Sales & Financial Reports")

  with get_conn() as conn:
    daily_sales = conn.execute("""
            SELECT DATE(order_date) AS sale_date, COUNT(*) AS orders, SUM(total_amount) AS revenue
            FROM orders WHERE status = 'Completed'
            GROUP BY DATE(order_date) ORDER BY sale_date DESC LIMIT 14
            """).fetchall()

    monthly_sales = conn.execute("""
            SELECT STRFTIME('%Y-%m', order_date) AS month, COUNT(*) AS orders, SUM(total_amount) AS revenue
            FROM orders WHERE status = 'Completed'
            GROUP BY month ORDER BY month DESC LIMIT 12
            """).fetchall()

    cashier_perf = conn.execute("""
            SELECT u.firstname AS cashier, COUNT(o.order_id) AS orders_handled, COALESCE(SUM(o.total_amount), 0) AS total_sales
            FROM users u
            LEFT JOIN orders o ON u.user_id = o.cashier_id AND o.status = 'Completed'
            GROUP BY u.user_id ORDER BY total_sales DESC
            """).fetchall()

  col_d, col_m = st.columns(2)
  with col_d.container(border=True):
    st.markdown("#### 📅 Daily Sales")
    if daily_sales:
      st.dataframe(
          pd.DataFrame(daily_sales, columns=["Date", "Orders", "Revenue (₱)"]),
          use_container_width=True,
          hide_index=True,
      )
    else:
      st.info("No daily sales recorded yet.")

  with col_m.container(border=True):
    st.markdown("#### 🗓️ Monthly Sales")
    if monthly_sales:
      st.dataframe(
          pd.DataFrame(
              monthly_sales, columns=["Month", "Orders", "Revenue (₱)"]
          ),
          use_container_width=True,
          hide_index=True,
      )
    else:
      st.info("No monthly sales recorded yet.")

  with st.container(border=True):
    st.markdown("#### 🏆 Cashier Sales Performance")
    if cashier_perf:
      st.dataframe(
          pd.DataFrame(
              cashier_perf,
              columns=["Cashier", "Orders Completed", "Total Revenue (₱)"],
          ),
          use_container_width=True,
          hide_index=True,
      )
    else:
      st.info("No cashier sales data yet.")
