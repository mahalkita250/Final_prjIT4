import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = "prj_coffeeshop.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def log_activity(user_id, activity, description=""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO activity_logs (user_id, activity, description) VALUES (?, ?, ?)",
            (user_id, activity, description),
        )


def show_admin_dashboard(current_user_id):
    st.markdown("## ☕ Café Admin Command Center")
    st.caption("Monitor daily revenue, track ingredient stock levels, and manage your menu.")

    # ==========================================
    # 1. KPI METRIC CARDS
    # ==========================================
    with get_conn() as conn:
        total_sales = conn.execute(
            "SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE status = 'Completed'"
        ).fetchone()[0]
        total_orders = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE status = 'Completed'"
        ).fetchone()[0]
        total_waste = conn.execute(
            "SELECT COALESCE(SUM(estimated_cost), 0) FROM waste_logs"
        ).fetchone()[0]
        low_stock = conn.execute(
            "SELECT ingredient_name, quantity, unit, minimum_stock FROM ingredients WHERE quantity <= minimum_stock"
        ).fetchall()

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

    st.divider()

    # ==========================================
    # 2. NAVIGATION TABS
    # ==========================================
    tab_overview, tab_menu, tab_inv, tab_purch, tab_waste, tab_users = st.tabs([
        "📊 Analytics & Overview",
        "📋 Menu & Recipes",
        "📦 Ingredients",
        "🚚 Suppliers & Restock",
        "🗑️ Waste & Audit Logs",
        "👥 Staff Accounts",
    ])

    # ------------------------------------------
    # TAB 1: VISUAL ANALYTICS OVERVIEW
    # ------------------------------------------
    with tab_overview:
        c_chart1, c_chart2 = st.columns(2)

        with c_chart1.container(border=True):
            st.markdown("#### 💳 Sales by Payment Method")
            with get_conn() as conn:
                pay_data = conn.execute(
                    "SELECT payment_method, SUM(total_amount) FROM orders WHERE status = 'Completed' GROUP BY payment_method"
                ).fetchall()
            if pay_data:
                df_pay = pd.DataFrame(pay_data, columns=["Method", "Total (₱)"]).set_index("Method")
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
                df_stock = pd.DataFrame(stock_data, columns=["Ingredient", "Quantity"]).set_index("Ingredient")
                st.bar_chart(df_stock, color="#A67B5B")
            else:
                st.info("Add ingredients to view stock charts.")

        with st.container(border=True):
            st.markdown("#### 🧾 Recent Transactions")
            with get_conn() as conn:
                recent_tx = conn.execute(
                    """
                    SELECT o.order_id, u.firstname, o.order_date, o.total_amount, o.payment_method, o.status
                    FROM orders o
                    JOIN users u ON o.cashier_id = u.user_id
                    ORDER BY o.order_id DESC LIMIT 10
                    """
                ).fetchall()
            if recent_tx:
                df_tx = pd.DataFrame(
                    recent_tx,
                    columns=["Order #", "Cashier", "Date", "Total (₱)", "Payment", "Status"],
                )
                st.dataframe(df_tx, use_container_width=True, hide_index=True)
            else:
                st.info("No orders recorded yet.")

    # ------------------------------------------
    # TAB 2: MENU & RECIPES
    # ------------------------------------------
    with tab_menu:
        col1, col2 = st.columns(2)

        with col1.container(border=True):
            st.markdown("#### 1. Add Category")
            cat_name = st.text_input("Category Name", placeholder="e.g., Iced Coffee, Pastries")
            cat_desc = st.text_input("Category Description", placeholder="Chilled espresso & milk drinks")
            if st.button("Save Category", type="primary") and cat_name:
                try:
                    with get_conn() as conn:
                        conn.execute(
                            "INSERT INTO categories (category_name, description) VALUES (?, ?)",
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
                cats = conn.execute("SELECT category_id, category_name FROM categories").fetchall()

            if not cats:
                st.info("Create a category above first.")
            else:
                cat_map = {name: cid for cid, name in cats}
                sel_cat = st.selectbox("Select Category", list(cat_map.keys()))
                prod_name = st.text_input("Product Name", placeholder="e.g., Spanish Latte")
                prod_desc = st.text_input("Product Description", placeholder="Espresso with condensed & fresh milk")
                prod_price = st.number_input("Price (₱)", min_value=0.0, value=140.0, step=5.0)
                prod_avail = st.selectbox("Availability", ["Available", "Unavailable"])

                if st.button("Add Product", type="primary") and prod_name:
                    with get_conn() as conn:
                        conn.execute(
                            """
                            INSERT INTO products (category_id, product_name, description, price, availability)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (cat_map[sel_cat], prod_name.strip(), prod_desc.strip(), prod_price, prod_avail),
                        )
                    log_activity(current_user_id, "Added Product", f"{prod_name} (₱{prod_price:,.2f})")
                    st.success(f"Added '{prod_name}' to menu!")
                    st.rerun()

        with col2.container(border=True):
            st.markdown("#### 3. Link Recipe Ingredients")
            with get_conn() as conn:
                prods = conn.execute("SELECT product_id, product_name FROM products").fetchall()
                ings = conn.execute("SELECT ingredient_id, ingredient_name, unit FROM ingredients").fetchall()

            if prods and ings:
                prod_map = {name: pid for pid, name in prods}
                ing_map = {f"{name} ({unit})": iid for iid, name, unit in ings}
                r_prod = st.selectbox("Product", list(prod_map.keys()))
                r_ing = st.selectbox("Ingredient", list(ing_map.keys()))
                r_qty = st.number_input("Quantity Used per Serving", min_value=0.01, value=1.0, step=0.5)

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
                    log_activity(current_user_id, "Updated Recipe", f"{r_prod} -> {r_ing}: {r_qty}")
                    st.success("Recipe saved!")
                    st.rerun()
            else:
                st.info("Add at least one product and one ingredient to build recipes.")

            st.divider()
            st.markdown("#### 4. Quick Availability Toggle")
            with get_conn() as conn:
                menu_rows = conn.execute(
                    """
                    SELECT p.product_id, p.product_name, c.category_name, p.price, p.availability
                    FROM products p
                    JOIN categories c ON p.category_id = c.category_id
                    """
                ).fetchall()
            if menu_rows:
                for pid, pname, cname, pprice, pavail in menu_rows:
                    mc1, mc2, mc3 = st.columns([3, 1, 1])
                    mc1.write(f"**{pname}** ({cname}) — ₱{pprice:,.2f}")
