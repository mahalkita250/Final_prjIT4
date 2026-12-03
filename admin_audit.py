import pandas as pd
import streamlit as st


def render_audit_tab(current_user_id, get_conn, log_activity):
  wc1, wc2 = st.columns([1, 1.5])

  with wc1.container(border=True):
    st.markdown("#### Log Spoilage / Waste")
    with get_conn() as conn:
      ings = conn.execute(
          "SELECT ingredient_id, ingredient_name, quantity, unit FROM"
          " ingredients"
      ).fetchall()

    if ings:
      w_map = {
          f"{name} ({qty} {unit})": (iid, qty)
          for iid, name, qty, unit in ings
      }
      w_ing = st.selectbox("Ingredient Wasted", list(w_map.keys()))
      w_qty = st.number_input("Quantity Wasted", min_value=0.01, value=1.0)
      w_cost = st.number_input(
          "Estimated Cost Loss (₱)", min_value=0.0, value=0.0
      )
      w_reason = st.text_input("Reason", placeholder="e.g., Expired milk")

      if st.button("Log Waste & Deduct Stock", type="primary"):
        iid, avail_qty = w_map[w_ing]
        if w_qty > avail_qty:
          st.error("Waste quantity exceeds current stock.")
        elif not w_reason.strip():
          st.warning("Please enter a reason.")
        else:
          with get_conn() as conn:
            conn.execute(
                "INSERT INTO waste_logs (ingredient_id, user_id, quantity,"
                " reason, estimated_cost) VALUES (?, ?, ?, ?, ?)",
                (iid, current_user_id, w_qty, w_reason.strip(), w_cost),
            )
            conn.execute(
                "UPDATE ingredients SET quantity = quantity - ?, updated_at ="
                " CURRENT_TIMESTAMP WHERE ingredient_id = ?",
                (w_qty, iid),
            )
            conn.execute(
                "INSERT INTO stock_movements (ingredient_id, user_id,"
                " movement_type, quantity, reason) VALUES (?, ?, 'Stock Out',"
                " ?, ?)",
                (iid, current_user_id, w_qty, f"Waste: {w_reason.strip()}"),
            )
          log_activity(
              current_user_id,
              "Logged Waste",
              f"{w_ing} (-{w_qty}): {w_reason}",
          )
          st.success("Waste logged and stock updated.")
          st.rerun()
    else:
      st.info("No ingredients available.")

  with wc2.container(border=True):
    st.markdown("#### 🛡️ Activity Audit Trail")
    with get_conn() as conn:
      logs = conn.execute("""
                SELECT a.log_id, u.firstname, a.activity, a.description, a.activity_date
                FROM activity_logs a
                JOIN users u ON a.user_id = u.user_id
                ORDER BY a.log_id DESC LIMIT 15
            """).fetchall()
    if logs:
      df_logs = pd.DataFrame(
          logs, columns=["ID", "User", "Action", "Details", "Timestamp"]
      )
      st.dataframe(df_logs, use_container_width=True, hide_index=True)
    else:
      st.info("No activity logs yet.")

  ac1, ac2 = st.columns(2)
  with ac1.container(border=True):
    st.markdown("#### 💵 Cash Drawer Shift Audit")
    with get_conn() as conn:
      sessions = conn.execute("""
                SELECT cs.session_id, u.firstname, cs.opening_cash, cs.expected_cash,
                       cs.actual_cash, cs.cash_difference, cs.status
                FROM cash_sessions cs
                JOIN users u ON cs.cashier_id = u.user_id
                ORDER BY cs.session_id DESC LIMIT 10
            """).fetchall()
    if sessions:
      df_s = pd.DataFrame(
          sessions,
          columns=[
              "Session",
              "Cashier",
              "Opening",
              "Expected",
              "Actual",
              "Diff",
              "Status",
          ],
      )
      st.dataframe(df_s, use_container_width=True, hide_index=True)
    else:
      st.info("No cash drawer shifts recorded yet.")

  with ac2.container(border=True):
    st.markdown("#### 🚫 Voided Orders Monitor")
    with get_conn() as conn:
      voided = conn.execute("""
                SELECT o.order_id, u.firstname, o.order_date, o.total_amount, o.payment_method
                FROM orders o
                JOIN users u ON o.cashier_id = u.user_id
                WHERE o.status = 'Voided'
                ORDER BY o.order_id DESC LIMIT 10
            """).fetchall()
    if voided:
      df_v = pd.DataFrame(
          voided,
          columns=["Order #", "Cashier", "Date", "Amount (₱)", "Method"],
      )
      st.dataframe(df_v, use_container_width=True, hide_index=True)
    else:
      st.success("No voided orders recorded.")


def render_users_tab(current_user_id, get_conn, log_activity):
  with st.container(border=True):
    st.markdown("#### ⏳ Pending Account Approvals")
    with get_conn() as conn:
      pending = conn.execute(
          "SELECT user_id, firstname, lastname, role, created_at FROM users"
          " WHERE status = 'pending' ORDER BY user_id ASC"
      ).fetchall()

    if not pending:
      st.info("No pending accounts waiting for verification.")
    else:
      for uid, fname, lname, role, created in pending:
        uc1, uc2, uc3 = st.columns([3, 1, 1])
        uc1.write(
            f"**{fname} {lname}** · Role: `{role.upper()}` · Registered:"
            f" {created}"
        )
        if uc2.button("✅ Approve", key=f"app_user_{uid}", type="primary"):
          with get_conn() as conn:
            conn.execute(
                "UPDATE users SET status = 'approved' WHERE user_id = ?", (uid,)
            )
          log_activity(
              current_user_id,
              "Approved Account",
              f"Approved {fname} {lname} (ID #{uid})",
          )
          st.success(f"Approved {fname} {lname}!")
          st.rerun()
        if uc3.button("❌ Reject", key=f"rej_user_{uid}"):
          with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE user_id = ?", (uid,))
          log_activity(
              current_user_id,
              "Rejected Account",
              f"Rejected {fname} {lname} (ID #{uid})",
          )
          st.warning(f"Rejected {fname} {lname}.")
          st.rerun()

  with st.container(border=True):
    st.markdown("#### ✅ Verified Active Accounts")
    with get_conn() as conn:
      active = conn.execute(
          "SELECT user_id, firstname, lastname, role, status, created_at FROM"
          " users WHERE status = 'approved' ORDER BY user_id ASC"
      ).fetchall()
    if active:
      df_u = pd.DataFrame(
          active,
          columns=[
              "ID",
              "First Name",
              "Last Name",
              "Role",
              "Status",
              "Created",
          ],
      )
      st.dataframe(df_u, use_container_width=True, hide_index=True)
