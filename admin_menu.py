from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st


def _ensure_menu_columns(get_conn):
    """Ensures image_url and cup size columns exist in SQLite without breaking old DBs."""
    with get_conn() as conn:
        for alter_sql in [
            "ALTER TABLE products ADD COLUMN image_url TEXT DEFAULT ''",
            "ALTER TABLE categories ADD COLUMN has_cup_sizes INTEGER DEFAULT 1",
            "ALTER TABLE products ADD COLUMN medium_addon REAL DEFAULT 15.0",
            "ALTER TABLE products ADD COLUMN large_addon REAL DEFAULT 30.0",
        ]:
            try:
                conn.execute(alter_sql)
            except sqlite3.OperationalError:
                pass


def _save_uploaded_image(uploaded_file, link_text):
    final_img = link_text.strip()
    if uploaded_file is not None:
        img_dir = Path("static/products")
        img_dir.mkdir(parents=True, exist_ok=True)
        save_path = img_dir / uploaded_file.name
        save_path.write_bytes(uploaded_file.getbuffer())
        final_img = str(save_path)
    return final_img


def render_menu_tab(current_user_id, get_conn, log_activity):
    _ensure_menu_columns(get_conn)
    left, right = st.columns(2, gap="large")

    # ==========================================================================
    # LEFT COLUMN: ADD / REMOVE CATEGORY & ADD PRODUCT (WITH PHOTO & CUP SIZES)
    # ==========================================================================
    with left.container(border=True):
        st.subheader("Add Category")
        cat = st.text_input("Category name", key="new_category_name")
        desc = st.text_input("Category description", key="new_category_desc")
        has_sizes = st.checkbox(
            "Ask for cup size & ounces (12 oz / 16 oz / 22 oz) in POS",
            value=True,
            key="new_category_sizes",
        )

        if st.button("Save Category", type="primary"):
            if not cat.strip():
                st.warning("Enter a category name first.")
            else:
                try:
                    with get_conn() as conn:
                        conn.execute(
                            "INSERT INTO categories(category_name, description, has_cup_sizes) VALUES(?,?,?)",
                            (cat.strip(), desc.strip(), 1 if has_sizes else 0),
                        )
                    log_activity(current_user_id, "Added Category", cat.strip())
                    st.success("Category saved.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That category already exists.")

        # --- REMOVE CATEGORY ---
        with get_conn() as conn:
            cat_rows = conn.execute(
                """
                SELECT c.category_id, c.category_name, c.has_cup_sizes, COUNT(p.product_id) AS item_count
                FROM categories c
                LEFT JOIN products p ON c.category_id = p.category_id
                GROUP BY c.category_id, c.category_name, c.has_cup_sizes
                ORDER BY c.category_name
                """
            ).fetchall()

        if cat_rows:
            with st.expander("🗑️ Manage / Remove Categories", expanded=False):
                for cr in cat_rows:
                    c_name, c_del = st.columns([4, 1], vertical_alignment="center")
                    size_badge = "🥤 Sizes ON" if cr["has_cup_sizes"] else "🍽️ Single Size"
                    c_name.write(f'**{cr["category_name"]}** ({cr["item_count"]} items • {size_badge})')
                    if c_del.button("🗑️", key=f"del_cat_{cr['category_id']}", help=f"Remove {cr['category_name']}"):
                        if cr["item_count"] > 0:
                            st.error(f'Cannot remove **{cr["category_name"]}** while it still has products.')
                        else:
                            with get_conn() as conn:
                                conn.execute("DELETE FROM categories WHERE category_id=?", (cr["category_id"],))
                            log_activity(current_user_id, "Removed Category", cr["category_name"])
                            st.success(f'Removed category **{cr["category_name"]}**.')
                            st.rerun()

        st.divider()
        st.subheader("Add Product")
        with get_conn() as conn:
            cats = conn.execute(
                "SELECT category_id, category_name, has_cup_sizes FROM categories ORDER BY category_name"
            ).fetchall()

        if cats:
            cmap = {r["category_name"]: r for r in cats}
            category = st.selectbox("Category", list(cmap))
            selected_cat_row = cmap[category]

            name = st.text_input("Product name", key="new_product_name")
            detail = st.text_area("Short description", key="new_product_desc", height=75)
            price = st.number_input("Base / Small (12 oz) price (₱)", min_value=0.0, value=100.0, step=5.0)

            # Show cup size add-on pricing only if category uses cup sizes
            if selected_cat_row["has_cup_sizes"]:
                s1, s2 = st.columns(2)
                med_addon = s1.number_input("Medium (16 oz) add-on (+₱)", min_value=0.0, value=15.0, step=5.0)
                lrg_addon = s2.number_input("Large (22 oz) add-on (+₱)", min_value=0.0, value=30.0, step=5.0)
            else:
                med_addon, lrg_addon = 0.0, 0.0

            status = st.selectbox("Availability", ["Available", "Unavailable"])

            img_file = st.file_uploader(
                "Upload product photo (optional)",
                type=["png", "jpg", "jpeg", "webp"],
                key="new_prod_file",
            )
            img_link = st.text_input("Or paste image URL", placeholder="https://...", key="new_prod_url")

            if st.button("Add Product", type="primary"):
                if not name.strip():
                    st.warning("Enter a product name.")
                else:
                    final_img = _save_uploaded_image(img_file, img_link)
                    with get_conn() as conn:
                        conn.execute(
                            """INSERT INTO products(category_id, product_name, description, price,
                                                    availability, image_url, medium_addon, large_addon)
                               VALUES(?,?,?,?,?,?,?,?)""",
                            (
                                selected_cat_row["category_id"],
                                name.strip(),
                                detail.strip(),
                                price,
                                status,
                                final_img,
                                med_addon,
                                lrg_addon,
                            ),
                        )
                    log_activity(current_user_id, "Added Product", name.strip())
                    st.success("Product added.")
                    st.rerun()
        else:
            st.info("Add a category before adding products.")

    # ==========================================================================
    # RIGHT COLUMN: RECIPES, AVAILABILITY/REMOVAL & UPDATE EXISTING PHOTO
    # ==========================================================================
    with right.container(border=True):
        st.subheader("Link Recipe Ingredients")
        with get_conn() as conn:
            products = conn.execute(
                "SELECT product_id, product_name, availability, price, medium_addon, large_addon, image_url FROM products ORDER BY product_name"
            ).fetchall()
            ingredients = conn.execute(
                "SELECT ingredient_id, ingredient_name, unit FROM ingredients ORDER BY ingredient_name"
            ).fetchall()

        if products and ingredients:
            pmap = {r["product_name"]: r["product_id"] for r in products}
            imap = {f'{r["ingredient_name"]} ({r["unit"]})': r["ingredient_id"] for r in ingredients}
            product = st.selectbox("Product for recipe", list(pmap))
            ingredient = st.selectbox("Ingredient", list(imap))
            amount = st.number_input("Quantity used per serving", min_value=0.01, value=1.0, step=0.5)

            if st.button("Save Recipe Ingredient"):
                with get_conn() as conn:
                    conn.execute(
                        """INSERT INTO recipe_items(product_id, ingredient_id, quantity_used)
                           VALUES(?,?,?) ON CONFLICT(product_id, ingredient_id)
                           DO UPDATE SET quantity_used=excluded.quantity_used""",
                        (pmap[product], imap[ingredient], amount),
                    )
                log_activity(current_user_id, "Updated Recipe", f"{product}: {ingredient} {amount}")
                st.success("Recipe saved.")
                st.rerun()

            # --- REMOVE LINKED RECIPE INGREDIENT ---
            with get_conn() as conn:
                linked = conn.execute(
                    """
                    SELECT ri.ingredient_id, i.ingredient_name, ri.quantity_used, i.unit
                    FROM recipe_items ri
                    JOIN ingredients i ON i.ingredient_id = ri.ingredient_id
                    WHERE ri.product_id = ?
                    ORDER BY i.ingredient_name
                    """,
                    (pmap[product],),
                ).fetchall()

            if linked:
                with st.expander(f"🗑️ Manage {product} Recipe ({len(linked)})", expanded=False):
                    for lr in linked:
                        r_lbl, r_del = st.columns([4, 1], vertical_alignment="center")
                        r_lbl.caption(f'{lr["ingredient_name"]} — {lr["quantity_used"]} {lr["unit"]}')
                        if r_del.button(
                            "🗑️",
                            key=f"del_ri_{pmap[product]}_{lr['ingredient_id']}",
                                                        help=f"Remove {lr['ingredient_name']} from {product}",
                        ):
                            with get_conn() as conn:
                                conn.execute(
                                    "DELETE FROM recipe_items WHERE product_id=? AND ingredient_id=?",
                                    (pmap[product], lr["ingredient_id"]),
                                )
                            log_activity(current_user_id, "Removed Recipe Item", f"{product}: {lr['ingredient_name']}")
                            st.rerun()

        st.divider()
        st.subheader("Update Product Status, Sizes & Photo")
        if products:
            prod_lookup = {r["product_name"]: r for r in products}
            edit_name = st.selectbox("Select product to update", list(prod_lookup), key="edit_prod_select")
            edit_row = prod_lookup[edit_name]

            new_avail = st.selectbox(
                "Availability",
                ["Available", "Unavailable"],
                index=0 if edit_row["availability"] == "Available" else 1,
                key="edit_prod_avail",
            )
            e1, e2, e3 = st.columns(3)
            new_price = e1.number_input(
                "Base Price (₱)",
                min_value=0.0,
                value=float(edit_row["price"]),
                step=5.0,
                key="edit_price",
            )
            new_med = e2.number_input(
                "16 oz (+₱)",
                min_value=0.0,
                value=float(edit_row["medium_addon"] or 15.0),
                step=5.0,
                key="edit_med",
            )
            new_lrg = e3.number_input(
                "22 oz (+₱)",
                min_value=0.0,
                value=float(edit_row["large_addon"] or 30.0),
                step=5.0,
                key="edit_lrg",
            )

            new_file = st.file_uploader(
                "Replace photo (optional)",
                type=["png", "jpg", "jpeg", "webp"],
                key="edit_prod_file",
            )
            new_url = st.text_input(
                "Or update image URL",
                value=edit_row["image_url"] or "",
                key="edit_prod_url",
            )

            if st.button("Save Product Changes", type="primary"):
                updated_img = _save_uploaded_image(new_file, new_url)
                with get_conn() as conn:
                    conn.execute(
                        """UPDATE products
                           SET availability=?, price=?, medium_addon=?, large_addon=?, image_url=?
                           WHERE product_id=?""",
                        (new_avail, new_price, new_med, new_lrg, updated_img, edit_row["product_id"]),
                    )
                log_activity(current_user_id, "Updated Product", edit_name)
                st.success(f"Updated **{edit_name}**.")
                st.rerun()
