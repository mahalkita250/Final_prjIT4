import sqlite3
import pandas as pd
import streamlit as st


def render_inventory_tab(current_user_id, get_conn, log_activity):
  ic1, ic2 = st.columns([1.2, 1.8])

  with ic1.container(border=True):
    st.markdown("#### Add New Ingredient")
    ing_name = st.text_input(
        "Ingredient Name", placeholder="e.g., Arabica Beans, Fresh Milk"
    )
    ing_qty = st.number_input("Initial Stock", min_value=0.0, value=0.0)
    ing_unit = st.selectbox("Unit", ["g", "ml", "pcs", "kg", "L"])
    ing_min = st.number_input(
        "Minimum Stock Alert Level", min_value=0.0, value=100.0
    )

    if st.button("Save Ingredient", type="primary") and ing_name:
      try:
        with get_conn() as conn:
          cur = conn.execute(
              "INSERT INTO ingredients (ingredient_name, quantity, unit,"
              " minimum_stock) VALUES (?, ?, ?, ?)",
              (ing_name.strip(), ing_qty, ing_unit, ing_min),
          )
          if ing_qty > 0:
            conn.execute(
                "INSERT INTO stock_movements (ingredient_id, user_id,"
                " movement_type, quantity, reason) VALUES (?, ?, 'Stock In',"
                " ?, 'Initial stock')",
                (cur.lastrowid, current_user_id, ing_qty),
            )
        log_activity(current_user_id, "Added Ingredient", ing_name)
        st.success(f"Added '{ing_name}'!")
        st.rerun()
      except sqlite3.IntegrityError:
        st.error("Ingredient already exists.")

    st.divider()
    st.markdown("#### Quick Stock Adjustment")
    with get_conn() as conn:
      all_ings = conn.execute(
          "SELECT ingredient_id, ingredient_name, quantity, unit FROM"
          " ingredients"
      ).fetchall()

    if all_ings:
      adj_map = {
          f"{name} ({qty} {unit})": (iid, qty)
          for iid, name, qty, unit in all_ings
      }
      sel_adj = st.selectbox("Select Ingredient", list(adj_map.keys()))
      move_type = st.selectbox(
          "Movement Type", ["Stock In", "Stock Out", "Adjustment"]
      )
      move_qty = st.number_input("Quantity", min_value=0.01, value=1.0)
      move_reason = st.text_input("Reason", placeholder="e.g., Physical count")

      if st.button("Apply Stock Update"):
        iid, current_qty = adj_map[sel_adj]
        if move_type == "Stock Out" and move_qty > current_qty:
          st.error("Cannot deduct more than available stock.")
        else:
          new_qty = (
              current_qty + move_qty
              if move_type == "Stock In"
              else (
                  current_qty - move_qty
                  if move_type == "Stock Out"
                  else move_qty
              )
          )
          with get_conn() as conn:
            conn.execute(
                "UPDATE ingredients SET quantity = ?, updated_at ="
                " CURRENT_TIMESTAMP WHERE ingredient_id = ?",
                (new_qty, iid),
            )
            conn.execute(
                "INSERT INTO stock_movements (ingredient_id, user_id,"
                " movement_type, quantity, reason) VALUES (?, ?, ?, ?, ?)",
                (
                    iid,
                    current_user_id,
                    move_type,
                    move_qty,
                    move_reason or "Manual update",
                ),
            )
          log_activity(
              current_user_id,
              "Stock Movement",
              f"{sel_adj}: {move_type} {move_qty}",
          )
          st.success("Stock updated!")
          st.rerun()

  with ic2.container(border=True):
    st.markdown("#### Current Inventory Table")
    with get_conn() as conn:
      inv_rows = conn.execute(
          "SELECT ingredient_id, ingredient_name, quantity, unit, minimum_stock,"
          " updated_at FROM ingredients ORDER BY ingredient_name ASC"
      ).fetchall()
    if inv_rows:
      df_inv = pd.DataFrame(
          inv_rows,
          columns=[
              "ID",
              "Ingredient",
              "Stock",
              "Unit",
              "Min Alert",
              "Last Updated",
          ],
      )
      st.dataframe(df_inv, use_container_width=True, hide_index=True)
    else:
      st.info("No ingredients recorded yet.")


def render_purchases_tab(current_user_id, get_conn, log_activity):
  pc1, pc2 = st.columns(2)

  with pc1.container(border=True):
    st.markdown("#### Add Supplier")
    sup_name = st.text_input(
        "Supplier Name", placeholder="e.g., Davao Roasters Co."
    )
    sup_contact = st.text_input("Contact Number", placeholder="09XX-XXX-XXXX")
    sup_email = st.text_input("Email", placeholder="orders@supplier.com")
    sup_addr = st.text_input("Address", placeholder="Digos City")

    if st.button("Save Supplier", type="primary") and sup_name:
      with get_conn() as conn:
        conn.execute(
            "INSERT INTO suppliers (supplier_name, contact_number, email,"
            " address) VALUES (?, ?, ?, ?)",
            (
                sup_name.strip(),
                sup_contact.strip(),
                sup_email.strip(),
                sup_addr.strip(),
            ),
        )
      log_activity(current_user_id, "Added Supplier", sup_name)
      st.success(f"Supplier '{sup_name}' saved!")
      st.rerun()

  with pc2.container(border=True):
    st.markdown("#### Record Ingredient Restock Purchase")
    with get_conn() as conn:
      sups = conn.execute(
          "SELECT supplier_id, supplier_name FROM suppliers"
      ).fetchall()
      ings = conn.execute(
          "SELECT ingredient_id, ingredient_name, unit FROM ingredients"
      ).fetchall()

    if sups and ings:
      sup_map = {name: sid for sid, name in sups}
      ing_map = {f"{name} ({unit})": iid for iid, name, unit in ings}
      p_sup = st.selectbox("Supplier", list(sup_map.keys()))
      p_ing = st.selectbox("Ingredient Restocked", list(ing_map.keys()))
      p_qty = st.number_input("Quantity Purchased", min_value=0.1, value=10.0)
      p_cost = st.number_input("Unit Cost (₱)", min_value=0.0, value=50.0)
      subtotal = p_qty * p_cost
      st.caption(f"Total Purchase Cost: **₱{subtotal:,.2f}**")

      if st.button("Record Restock & Update Stock", type="primary"):
        iid = ing_map[p_ing]
        with get_conn() as conn:
          cur = conn.execute(
              "INSERT INTO purchases (supplier_id, user_id, total_amount,"
              " status) VALUES (?, ?, ?, 'Received')",
              (sup_map[p_sup], current_user_id, subtotal),
          )
          pid = cur.lastrowid
          conn.execute(
              "INSERT INTO purchase_items (purchase_id, ingredient_id,"
              " quantity, unit_cost, subtotal) VALUES (?, ?, ?, ?, ?)",
              (pid, iid, p_qty, p_cost, subtotal),
          )
          conn.execute(
              "UPDATE ingredients SET quantity = quantity + ?, updated_at ="
              " CURRENT_TIMESTAMP WHERE ingredient_id = ?",
              (p_qty, iid),
          )
          conn.execute(
              "INSERT INTO stock_movements (ingredient_id, user_id,"
              " movement_type, quantity, reason) VALUES (?, ?, 'Stock In', ?,"
              " ?)",
              (iid, current_user_id, p_qty, f"Purchase #{pid} from {p_sup}"),
          )
        log_activity(
            current_user_id,
            "Recorded Purchase",
            f"{p_ing} +{p_qty} (₱{subtotal:,.2f})",
        )
        st.success("Restock recorded and inventory increased!")
        st.rerun()
    else:
      st.info("Add at least one supplier and one ingredient first.")
