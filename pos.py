import streamlit as st
import pandas as pd
from database import db_session, log_activity


def render_pos_terminal(user_id, get_conn):
    st.title("☕ Staff Point of Sale")
    st.caption("Add items to the cart, review the order, then take payment.")

    with get_conn() as conn:
        products = conn.execute("""
            SELECT product_id, product_name, price FROM products
            WHERE availability='Available' ORDER BY product_name
        """).fetchall()

    if not products:
        st.info("There are no available products yet. Ask the administrator to add menu items.")
        return

    product_map = {f'{p["product_name"]} — ₱{p["price"]:,.2f}': dict(p) for p in products}
    st.session_state.setdefault("cart", {})
    add_col1, add_col2, add_col3 = st.columns([3, 1, 1])
    with add_col1:
        selected = st.selectbox("Choose a product", list(product_map.keys()))
    with add_col2:
        qty = st.number_input("Quantity", min_value=1, max_value=99, value=1, step=1)
    with add_col3:
        st.write("")
        st.write("")
        if st.button("＋ Add to Cart", type="primary", use_container_width=True):
            product = product_map[selected]
            pid = product["product_id"]
            if pid in st.session_state["cart"]:
                st.session_state["cart"][pid]["quantity"] += int(qty)
            else:
                st.session_state["cart"][pid] = {
                    "name": product["product_name"], "price": float(product["price"]),
                    "quantity": int(qty)
                }
            st.rerun()

    st.divider()
    st.subheader("Your Cart")
    cart = st.session_state["cart"]
    if not cart:
        st.info("Your cart is empty. Choose a product above to get started.")
        return

    cart_rows = []
    remove_id = None
    for pid, item in list(cart.items()):
        c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1])
        c1.write(f"**{item['name']}**")
        new_qty = c2.number_input("Qty", min_value=1, max_value=99, value=int(item["quantity"]), key=f"cart_qty_{pid}")
        cart[pid]["quantity"] = int(new_qty)
        c3.write(f"₱{item['price'] * new_qty:,.2f}")
        if c4.button("Remove", key=f"remove_{pid}"):
            remove_id = pid
        cart_rows.append({"Product": item["name"], "Qty": new_qty, "Unit Price": item["price"], "Line Total": item["price"] * new_qty})
    if remove_id is not None:
        del cart[remove_id]
        st.rerun()

    subtotal = sum(x["price"] * x["quantity"] for x in cart.values())
    pay1, pay2, pay3 = st.columns(3)
    with pay1:
        st.metric("Subtotal", f"₱{subtotal:,.2f}")
        discount = st.number_input("Discount (₱)", min_value=0.0, max_value=float(subtotal), value=0.0, step=5.0)
    total = max(0.0, subtotal - discount)
    with pay2:
        st.metric("Total Due", f"₱{total:,.2f}")
        method = st.selectbox("Payment Method", ["Cash", "GCash", "Card"])
    with pay3:
        st.metric("Change", "Shown after payment")
        received = st.number_input("Amount Received (₱)", min_value=0.0, value=float(total), step=10.0)

    if method != "Cash":
        received = total
        st.caption("For GCash and Card, the amount received is set to the total due.")
    if received < total:
        st.warning("The amount received is less than the total due.")
    if st.button("Complete Order", type="primary", disabled=(not cart or received < total)):
        try:
            with db_session() as conn:
                # Collect ingredient usage for all cart lines and verify stock before saving.
                ingredient_needs = {}
                for pid, item in cart.items():
                    recipe = conn.execute("""
                        SELECT ri.ingredient_id, ri.quantity_used, i.ingredient_name, i.quantity, i.unit
                        FROM recipe_items ri JOIN ingredients i ON i.ingredient_id=ri.ingredient_id
                        WHERE ri.product_id=?
                    """, (pid,)).fetchall()
                    for r in recipe:
                        ingredient_needs.setdefault(r["ingredient_id"], {
                            "amount": 0.0, "name": r["ingredient_name"],
                            "available": float(r["quantity"]), "unit": r["unit"]
                        })
                        ingredient_needs[r["ingredient_id"]]["amount"] += float(r["quantity_used"]) * item["quantity"]

                for need in ingredient_needs.values():
                    if need["amount"] > need["available"]:
                        raise ValueError(f"Not enough {need['name']}. Needed {need['amount']:g} {need['unit']}, available {need['available']:g} {need['unit']}.")

                cur = conn.execute("""
                    INSERT INTO orders(cashier_id, subtotal, discount, total_amount,
                                       amount_received, change_amount, payment_method, status)
                    VALUES(?,?,?,?,?,?,?,'Completed')
                """, (user_id, subtotal, discount, total, received, received-total, method))
                order_id = cur.lastrowid

                for pid, item in cart.items():
                    line_total = item["price"] * item["quantity"]
                    conn.execute("""
                        INSERT INTO order_items(order_id, product_id, quantity, unit_price, line_total)
                        VALUES(?,?,?,?,?)
                    """, (order_id, pid, item["quantity"], item["price"], line_total))

                for iid, need in ingredient_needs.items():
                    conn.execute(
                        "UPDATE ingredients SET quantity=quantity-?, updated_at=CURRENT_TIMESTAMP WHERE ingredient_id=?",
                        (need["amount"], iid)
                    )
                    conn.execute("""
                        INSERT INTO stock_movements(ingredient_id,user_id,movement_type,quantity,reason)
                        VALUES(?,?,'Stock Out',?,?)
                    """, (iid, user_id, need["amount"], f"Order #{order_id} recipe usage"))

                conn.execute(
                    "INSERT INTO activity_logs(user_id,activity,description) VALUES(?,?,?)",
                    (user_id, "Completed Order", f"Order #{order_id} — ₱{total:,.2f}")
                )

            receipt = {
                "order_id": order_id, "items": [dict(x) for x in cart.values()],
                "subtotal": subtotal, "discount": discount, "total": total,
                "received": received, "change": received-total, "method": method
            }
            st.session_state["last_receipt"] = receipt
            st.session_state["cart"] = {}
            st.success(f"Order #{order_id} completed successfully!")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Order was not saved. Please try again. Details: {exc}")

    receipt = st.session_state.get("last_receipt")
    if receipt:
        st.divider()
        st.subheader(f"Receipt — Order #{receipt['order_id']}")
        for item in receipt["items"]:
            st.write(f"{item['name']} × {item['quantity']} — ₱{item['price']*item['quantity']:,.2f}")
        st.write(f"Subtotal: ₱{receipt['subtotal']:,.2f}")
        st.write(f"Discount: ₱{receipt['discount']:,.2f}")
        st.markdown(f"**Total: ₱{receipt['total']:,.2f}**")
        st.write(f"Payment: {receipt['method']} | Received: ₱{receipt['received']:,.2f} | Change: ₱{receipt['change']:,.2f}")
        if st.button("Clear Receipt"):
            st.session_state.pop("last_receipt", None)
            st.rerun()
