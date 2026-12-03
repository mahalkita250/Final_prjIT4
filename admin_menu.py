import sqlite3
import pandas as pd
import streamlit as st


def render_menu_tab(current_user_id, get_conn, log_activity):
  col1, col2 = st.columns(2)

  with col1.container(border=True):
    st.markdown("#### 1. Add Category")
    cat_name = st.text_input(
        "Category Name", placeholder="e.g., Iced Coffee, Pastries"
    )
    cat_desc = st.text_input(
        "Category Description", placeholder="Chilled espresso & milk drinks"
    )
    if st.button("Save Category", type="primary") and cat_name:
      try:
        with get_conn() as conn:
          conn.execute(
              "INSERT INTO categories (category_name, description) VALUES (?,"
              " ?)",
              (cat_name.strip(), cat_desc.strip()),
          )
        log_activity(current_user_id, "Added Category", cat_name)
        st.success(f"Category '{cat_name}' added!")
        st.rerun()
      except sqlite3.IntegrityError:
        st.error("That category already exists.")

    st.divider()
    st.markdown("#### 2. Add New Product")
    with get_conn() as conn:
      cats = conn.execute(
          "SELECT category_id, category_name FROM categories"
      ).fetchall()

    if not cats:
      st.info("Create a category above first.")
    else:
      cat_map = {name: cid for cid, name in cats}
      sel_cat = st.selectbox("Select Category", list(cat_map.keys()))
      prod_name = st.text_input(
          "Product Name", placeholder="e.g., Spanish Latte"
      )
      prod_desc = st.text_input(
          "Product Description", placeholder="Espresso with condensed milk"
      )
      prod_price = st.number_input(
          "Price (₱)", min_value=0.0, value=140.0, step=5.0
      )
      prod_avail = st.selectbox("Availability", ["Available", "Unavailable"])

      if st.button("Add Product", type="primary") and prod_name:
        with get_conn() as conn:
          conn.execute(
              "INSERT INTO products (category_id, product_name, description,"
              " price, availability) VALUES (?, ?, ?, ?, ?)",
              (
                  cat_map[sel_cat],
                  prod_name.strip(),
                  prod_desc.strip(),
                  prod_price,
                  prod_avail,
              ),
          )
        log_activity(
            current_user_id,
            "Added Product",
            f"{prod_name} (₱{prod_price:,.2f})",
        )
        st.success(f"Added '{prod_name}' to menu!")
        st.rerun()

  with col2.container(border=True):
    st.markdown("#### 3. Link Recipe Ingredients")
    with get_conn() as conn:
      prods = conn.execute(
          "SELECT product_id, product_name FROM products"
      ).fetchall()
      ings = conn.execute(
          "SELECT ingredient_id, ingredient_name, unit FROM ingredients"
      ).fetchall()

    if prods and ings:
      prod_map = {name: pid for pid, name in prods}
      ing_map = {f"{name} ({unit})": iid for iid, name, unit in ings}
      r_prod = st.selectbox("Product", list(prod_map.keys()))
      r_ing = st.selectbox("Ingredient", list(ing_map.keys()))
      r_qty = st.number_input(
          "Quantity Used per Serving", min_value=0.01, value=1.0, step=0.5
      )

      if st.button("Save Recipe Ingredient", type="primary"):
        with get_conn() as conn:
          conn.execute(
              """
                        INSERT INTO recipe_items (product_id, ingredient_id, quantity_used)
                        VALUES (?, ?, ?)
                        ON CONFLICT(product_id, ingredient_id) DO UPDATE SET quantity_used = excluded.quantity_used
                    """,
              (prod_map[r_prod], ing_map[r_ing], r_qty),
          )
        log_activity(
            current_user_id, "Updated Recipe", f"{r_prod} -> {r_ing}: {r_qty}"
        )
        st.success("Recipe saved!")
        st.rerun()
    else:
      st.info("Add at least one product and one ingredient to build recipes.")

    st.divider()
    st.markdown("#### 4. Quick Availability Toggle")
    with get_conn() as conn:
      menu_rows = conn.execute("""
                SELECT p.product_id, p.product_name, c.category_name, p.price, p.availability
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
            """).fetchall()
    if menu_rows:
      for pid, pname, cname, pprice, pavail in menu_rows:
        mc1, mc2, mc3 = st.columns([3, 1.2, 1])
        mc1.write(f"**{pname}** ({cname}) — ₱{pprice:,.2f}")
        mc2.caption(
            "🟢 Available" if pavail == "Available" else "🔴 Unavailable"
        )
        new_status = "Unavailable" if pavail == "Available" else "Available"
        if mc3.button("Toggle", key=f"tog_prod_{pid}"):
          with get_conn() as conn:
            conn.execute(
                "UPDATE products SET availability = ? WHERE product_id = ?",
                (new_status, pid),
            )
          log_activity(
              current_user_id, "Toggled Availability", f"{pname} -> {new_status}"
          )
          st.rerun()
    else:
      st.info("No products added yet.")

  with st.container(border=True):
    st.markdown("#### 💰 Product Cost & Profit Margin Breakdown")
    with get_conn() as conn:
      margin_rows = conn.execute("""
                SELECT p.product_name, p.price,
                       COALESCE(SUM(ri.quantity_used * COALESCE((
                           SELECT pi.unit_cost FROM purchase_items pi
                           WHERE pi.ingredient_id = ri.ingredient_id
                           ORDER BY pi.purchase_item_id DESC LIMIT 1
                       ), 0)), 0)
                FROM products p
                LEFT JOIN recipe_items ri ON p.product_id = ri.product_id
                GROUP BY p.product_id, p.product_name, p.price
            """).fetchall()
    if margin_rows:
      df_m = pd.DataFrame(
          margin_rows,
          columns=["Product", "Selling Price (₱)", "Ingredient Cost (₱)"],
      )
      df_m["Profit (₱)"] = (
          df_m["Selling Price (₱)"] - df_m["Ingredient Cost (₱)"]
      )
      st.dataframe(df_m, use_container_width=True, hide_index=True)
