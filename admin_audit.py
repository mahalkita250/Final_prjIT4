import streamlit as st


def _render_clean_table(headers, rows_html, max_height="340px"):
    st.markdown(
        f"""
        <div style="max-height: {max_height}; overflow-y: auto; border: 1px solid #E6CCB2; border-radius: 10px; background: #FFFDF9;">
            <table style="width: 100%; border-collapse: collapse; font-size: 13.5px; background: #FFFDF9;">
                <thead>
                    <tr>
                        {''.join(f'<th style="background:#F5EBE0; color:#5E3023; font-weight:700; text-align:left; padding:10px 14px; border-bottom:2px solid #E6CCB2; position:sticky; top:0; z-index:1;">{h}</th>' for h in headers)}
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_audit_tab(current_user_id, get_conn, log_activity):
    sub_waste, sub_logs, sub_shifts = st.tabs([
        "🗑️ Waste & Voided Orders",
        "📜 Activity Audit Trail",
        "💵 Cash Drawer Shifts",
    ])

    # ==========================================================================
    # SUB-TAB 1: WASTE LOGGING & VOIDED ORDERS (CLEAN 2-COLUMN LAYOUT)
    # ==========================================================================
    with sub_waste:
        col_waste, col_void = st.columns([1, 1.3], gap="medium")

        with col_waste.container(border=True):
            st.subheader("🗑️ Log Spoilage / Waste")
            with get_conn() as conn:
                ingredients = conn.execute(
                    "SELECT ingredient_id, ingredient_name, quantity, unit FROM ingredients ORDER BY ingredient_name"
                ).fetchall()

            if ingredients:
                imap = {f'{r["ingredient_name"]} ({r["quantity"]:g} {r["unit"]})': dict(r) for r in ingredients}
                chosen = st.selectbox("Ingredient wasted", list(imap))
                amount = st.number_input("Quantity wasted", min_value=0.01, value=1.0)
                cost = st.number_input("Estimated cost loss (₱)", min_value=0.0, value=0.0)
                reason = st.text_input("Reason", placeholder="e.g. Expired milk")

                if st.button("Log Waste & Deduct Stock", type="primary", use_container_width=True):
                    item = imap[chosen]
                    if amount > item["quantity"]:
                        st.error("Waste quantity is greater than current stock.")
                    elif not reason.strip():
                        st.warning("Please enter a reason.")
                    else:
                        with get_conn() as conn:
                            conn.execute(
                                "INSERT INTO waste_logs(ingredient_id, user_id, quantity, reason, estimated_cost) VALUES(?,?,?,?,?)",
                                (item["ingredient_id"], current_user_id, amount, reason.strip(), cost),
                            )
                            conn.execute(
                                "UPDATE ingredients SET quantity = quantity - ?, updated_at = CURRENT_TIMESTAMP WHERE ingredient_id = ?",
                                (amount, item["ingredient_id"]),
                            )
                            conn.execute(
                                "INSERT INTO stock_movements(ingredient_id, user_id, movement_type, quantity, reason) VALUES(?,?,'Stock Out',?,?)",
                                (item["ingredient_id"], current_user_id, amount, "Waste: " + reason.strip()),
                            )
                        log_activity(current_user_id, "Logged Waste", f'{item["ingredient_name"]}: -{amount:g}')
                        st.success("Waste recorded and stock deducted.")
                        st.rerun()
            else:
                st.info("No ingredients available.")

        with col_void.container(border=True):
            st.subheader("🚫 Voided Orders")
            with get_conn() as conn:
                voided_rows = conn.execute(
                    """
                    SELECT o.order_id, u.firstname, o.order_date, o.total_amount, o.payment_method
                    FROM orders o
                    JOIN users u ON u.user_id = o.cashier_id
                    WHERE o.status = 'Voided'
                    ORDER BY o.order_id DESC LIMIT 10
                    """
                ).fetchall()

            if voided_rows:
                rows_html = "".join(
                    f"<tr style='border-bottom:1px solid #EFE3D4;'>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'><strong>#{r['order_id']}</strong></td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>{r['firstname']}</td>"
                    f"<td style='padding:9px 12px; color:#7F5539; font-size:12px;'>{r['order_date']}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>₱{r['total_amount']:,.2f}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>{r['payment_method']}</td>"
                    f"</tr>"
                    for r in voided_rows
                )
                _render_clean_table(
                    ["Order #", "Cashier", "Date", "Amount", "Method"],
                    rows_html,
                    max_height="310px",
                )
            else:
                st.info("No voided orders.")

    # ==========================================================================
    # SUB-TAB 2: DEDICATED ACTIVITY AUDIT TRAIL (BOUNDED HEIGHT + FILTERS)
    # ==========================================================================
    with sub_logs:
        with st.container(border=True):
            header_col, filter_col, limit_col = st.columns([2, 1.3, 1], vertical_alignment="center")
            header_col.subheader("📜 System Activity Log")

            with get_conn() as conn:
                actions = [
                    r["activity"]
                    for r in conn.execute("SELECT DISTINCT activity FROM activity_logs ORDER BY activity").fetchall()
                ]

            selected_action = filter_col.selectbox(
                "Filter Action",
                ["All Actions"] + actions,
                label_visibility="collapsed",
                key="audit_action_filter",
            )
            row_limit = limit_col.selectbox(
            "Rows",
            [5, 10, 25, 50],
            index=0,
            format_func=lambda n: f"Show {n} rows",
            label_visibility="collapsed",
            key="audit_row_limit",
        )



            query = """
                SELECT a.log_id, u.firstname, a.activity, a.description, a.activity_date
                FROM activity_logs a
                JOIN users u ON u.user_id = a.user_id
            """
            params = []
            if selected_action != "All Actions":
                query += " WHERE a.activity = ?"
                params.append(selected_action)
            query += " ORDER BY a.log_id DESC LIMIT ?"
            params.append(row_limit)

            with get_conn() as conn:
                logs = conn.execute(query, params).fetchall()

            if logs:
                rows_html = "".join(
                    f"<tr style='border-bottom:1px solid #EFE3D4;'>"
                    f"<td style='padding:9px 14px; color:#2C1E16;'><strong>#{r['log_id']}</strong></td>"
                    f"<td style='padding:9px 14px; color:#2C1E16;'>{r['firstname']}</td>"
                    f"<td style='padding:9px 14px;'><span style='background:#EFE0D1; color:#6F3710; font-weight:600; font-size:12px; padding:3px 10px; border-radius:999px;'>{r['activity']}</span></td>"
                    f"<td style='padding:9px 14px; color:#2C1E16;'>{r['description'] or '—'}</td>"
                    f"<td style='padding:9px 14px; color:#7F5539; font-size:12px;'>{r['activity_date']}</td>"
                    f"</tr>"
                    for r in logs
                )
                _render_clean_table(
                    ["ID", "Staff", "Action", "Details", "Timestamp"],
                    rows_html,
                    max_height="340px",
                )
            else:
                st.info("No activity logs found for this filter.")

    # ==========================================================================
    # SUB-TAB 3: CASH DRAWER SHIFT AUDIT
    # ==========================================================================
    with sub_shifts:
        with st.container(border=True):
            st.subheader("💵 Cash Drawer Shift Audit")
            with get_conn() as conn:
                shift_rows = conn.execute(
                    """
                    SELECT cs.session_id, u.firstname, cs.opening_cash, cs.expected_cash,
                           cs.actual_cash, cs.cash_difference, cs.status
                    FROM cash_sessions cs
                    JOIN users u ON u.user_id = cs.cashier_id
                    ORDER BY cs.session_id DESC LIMIT 15
                    """
                ).fetchall()

            if shift_rows:
                rows_html = "".join(
                    f"<tr style='border-bottom:1px solid #EFE3D4;'>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'><strong>#{r['session_id']}</strong></td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>{r['firstname']}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>₱{r['opening_cash']:,.2f}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>₱{r['expected_cash']:,.2f}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>₱{r['actual_cash']:,.2f}</td>"
                    f"<td style='padding:9px 12px; color:#2C1E16;'>₱{r['cash_difference']:,.2f}</td>"
                    f"<td style='padding:9px 12px;'><span style='background:#EFE0D1; color:#6F3710; font-weight:600; font-size:12px; padding:2px 8px; border-radius:999px;'>{r['status']}</span></td>"
                    f"</tr>"
                    for r in shift_rows
                )
                _render_clean_table(
                    ["Shift", "Cashier", "Opening", "Expected", "Actual", "Diff", "Status"],
                    rows_html,
                    max_height="340px",
                )
            else:
                st.info("No cash drawer shifts recorded.")


def render_users_tab(current_user_id, get_conn, log_activity):
    with st.container(border=True):
        st.subheader("🔔 Pending Staff Accounts")
        with get_conn() as conn:
            pending = conn.execute(
                """
                SELECT user_id, firstname, lastname, created_at
                FROM users
                WHERE status = 'pending' AND role = 'staff'
                ORDER BY user_id
                """
            ).fetchall()

        if not pending:
            st.info("No accounts are waiting for approval.")

        for user in pending:
            c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="center")
            c1.write(f'**{user["firstname"]} {user["lastname"]}** · Registered {user["created_at"] or "date unavailable"}')
            if c2.button("Approve", key=f"approve_{user['user_id']}", type="primary", use_container_width=True):
                with get_conn() as conn:
                    conn.execute(
                        "UPDATE users SET status = 'approved' WHERE user_id = ? AND role = 'staff' AND status = 'pending'",
                        (user["user_id"],),
                    )
                log_activity(current_user_id, "Approved Account", f'{user["firstname"]} {user["lastname"]}')
                st.success("Account approved.")
                st.rerun()
            if c3.button("Reject", key=f"reject_{user['user_id']}", use_container_width=True):
                log_activity(
                    current_user_id,
                    "Rejected Account",
                    f'{user["firstname"]} {user["lastname"]} (ID {user["user_id"]})',
                )
                with get_conn() as conn:
                    conn.execute(
                        "DELETE FROM users WHERE user_id = ? AND role = 'staff' AND status = 'pending'",
                        (user["user_id"],),
                    )
                st.warning("Pending account rejected.")
                st.rerun()

    st.write("")

    with st.container(border=True):
        st.subheader("👥 Approved Staff Accounts")
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT user_id, firstname, lastname, role, status, created_at FROM users WHERE status = 'approved' ORDER BY user_id"
            ).fetchall()

        if rows:
            rows_html = "".join(
                f"<tr style='border-bottom:1px solid #EFE3D4;'>"
                f"<td style='padding:9px 14px; color:#2C1E16;'><strong>#{r['user_id']}</strong></td>"
                f"<td style='padding:9px 14px; color:#2C1E16;'>{r['firstname']} {r['lastname']}</td>"
                f"<td style='padding:9px 14px;'><span style='background:#EFE0D1; color:#6F3710; font-weight:600; font-size:12px; padding:3px 10px; border-radius:999px;'>{r['role'].capitalize()}</span></td>"
                f"<td style='padding:9px 14px; color:#2E7D32; font-weight:600;'>● {r['status'].capitalize()}</td>"
                f"<td style='padding:9px 14px; color:#7F5539; font-size:12px;'>{r['created_at'] or '—'}</td>"
                f"</tr>"
                for r in rows
            )
            _render_clean_table(["ID", "Full Name", "Role", "Status", "Registered"], rows_html)
        else:
            st.info("No approved accounts.")
