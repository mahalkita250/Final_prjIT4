
import streamlit as st
import pandas as pd

from database import get_connection, log_activity
from admin_menu import render_menu_tab
from admin_inventory import render_inventory_tab, render_purchases_tab


def show_admin_dashboard(current_user_id):

    st.title("☕ Calm Brew Admin Dashboard")
    st.caption("Manage your shop from one place.")

    # ==========================================================================
    # DASHBOARD DATA
    # ==========================================================================

    with get_connection() as conn:

        sales = conn.execute("""
            SELECT COALESCE(SUM(total_amount),0)
            FROM orders
            WHERE status='Completed'
            AND date(order_date)=date('now','localtime')
        """).fetchone()[0]

        orders = conn.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE status='Completed'
            AND date(order_date)=date('now','localtime')
        """).fetchone()[0]

        product_count = conn.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        low_stock = conn.execute(
            """
            SELECT COUNT(*)
            FROM ingredients
            WHERE quantity <= minimum_stock
            """
        ).fetchone()[0]

        recent = conn.execute("""
            SELECT o.order_id, u.firstname, o.order_date,
                   o.total_amount, o.payment_method
            FROM orders o
            JOIN users u ON u.user_id=o.cashier_id
            ORDER BY o.order_id DESC
            LIMIT 8
        """).fetchall()

    # ==========================================================================
    # DASHBOARD METRICS
    # ==========================================================================

    m1, m2, m3, m4 = st.columns(4)

    m1.metric("Today's Sales", f"₱{sales:,.2f}")
    m2.metric("Orders Today", orders)
    m3.metric("Menu Products", product_count)
    m4.metric("Low Stock Items", low_stock)

    # ==========================================================================
    # ADMIN DASHBOARD TABS
    # ==========================================================================

    tabs = st.tabs([
        "Overview",
        "Menu & Recipes",
        "Ingredients",
        "Suppliers & Restock"
    ])

    # ==========================================================================
    # TAB 1: OVERVIEW
    # ==========================================================================

    with tabs[0]:

        left, right = st.columns([1.2, 1])

        with left:

            st.subheader("Recent Orders")

            if recent:
                st.dataframe(
                    pd.DataFrame([dict(r) for r in recent]),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No orders have been recorded yet.")

        with right:

            st.subheader("Inventory Alerts")

            with get_connection() as conn:

                low = conn.execute("""
                    SELECT ingredient_name, quantity, unit, minimum_stock
                    FROM ingredients
                    WHERE quantity <= minimum_stock
                    ORDER BY quantity ASC
                """).fetchall()

            if low:
                st.dataframe(
                    pd.DataFrame([dict(r) for r in low]),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success(
                    "All ingredients are above their minimum stock level."
                )

        st.subheader("Sales by Payment Method")

        with get_connection() as conn:

            payment = conn.execute("""
                SELECT payment_method, SUM(total_amount) AS total
                FROM orders
                WHERE status='Completed'
                GROUP BY payment_method
            """).fetchall()

        if payment:
            st.bar_chart(
                pd.DataFrame([dict(r) for r in payment])
                .set_index("payment_method")
            )
        else:
            st.info(
                "Sales charts will appear after the first completed order."
            )

    # ==========================================================================
    # TAB 2: MENU & RECIPES
    # ==========================================================================

    with tabs[1]:

        render_menu_tab(
            current_user_id,
            get_connection,
            log_activity
        )

    # ==========================================================================
    # TAB 3: INGREDIENTS
    # ==========================================================================

    with tabs[2]:

        render_inventory_tab(
            current_user_id,
            get_connection,
            log_activity
        )

    # ==========================================================================
    # TAB 4: SUPPLIERS & RESTOCK
    # ==========================================================================

    with tabs[3]:

        render_purchases_tab(
            current_user_id,
            get_connection,
            log_activity
        )
