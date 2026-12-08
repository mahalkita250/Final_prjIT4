import sqlite3
import pandas as pd
import streamlit as st


def render_inventory_tab(current_user_id, get_conn, log_activity):
    left,right = st.columns([1,1.6])
    with left.container(border=True):
        st.subheader("Add Ingredient")
        name = st.text_input("Ingredient name",key="ingredient_name")
        qty = st.number_input("Starting quantity",min_value=0.0,value=0.0)
        unit = st.selectbox("Unit",["g","ml","pcs","kg","L"])
        minimum = st.number_input("Low-stock alert level",min_value=0.0,value=100.0)
        if st.button("Save Ingredient",type="primary"):
            if not name.strip():
                st.warning("Enter an ingredient name.")
            else:
                try:
                    with get_conn() as conn:
                        cur=conn.execute("INSERT INTO ingredients(ingredient_name,quantity,unit,minimum_stock) VALUES(?,?,?,?)",(name.strip(),qty,unit,minimum))
                        if qty>0:
                            conn.execute("INSERT INTO stock_movements(ingredient_id,user_id,movement_type,quantity,reason) VALUES(?,?,'Stock In',?,'Initial stock')",(cur.lastrowid,current_user_id,qty))
                    log_activity(current_user_id,"Added Ingredient",name.strip())
                    st.success("Ingredient saved.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That ingredient already exists.")

        st.divider()
        st.subheader("Adjust Stock")
        with get_conn() as conn:
            ingredients=conn.execute("SELECT ingredient_id,ingredient_name,quantity,unit FROM ingredients ORDER BY ingredient_name").fetchall()
        if ingredients:
            imap={f'{r["ingredient_name"]} ({r["quantity"]:g} {r["unit"]})':dict(r) for r in ingredients}
            chosen=st.selectbox("Ingredient to adjust",list(imap))
            movement=st.selectbox("Movement",["Stock In","Stock Out","Adjustment"])
            amount=st.number_input("Quantity",min_value=0.01,value=1.0)
            reason=st.text_input("Reason",placeholder="e.g. Physical stock count")
            if st.button("Update Stock"):
                item=imap[chosen]
                if movement=="Stock Out" and amount>item["quantity"]:
                    st.error("You cannot remove more than the available stock.")
                else:
                    new_qty=item["quantity"]+amount if movement=="Stock In" else item["quantity"]-amount if movement=="Stock Out" else amount
                    with get_conn() as conn:
                        conn.execute("UPDATE ingredients SET quantity=?,updated_at=CURRENT_TIMESTAMP WHERE ingredient_id=?",(new_qty,item["ingredient_id"]))
                        conn.execute("INSERT INTO stock_movements(ingredient_id,user_id,movement_type,quantity,reason) VALUES(?,?,?,?,?)",(item["ingredient_id"],current_user_id,movement,amount,reason.strip() or "Manual adjustment"))
                    log_activity(current_user_id,"Stock Movement",f'{item["ingredient_name"]}: {movement} {amount:g}')
                    st.success("Stock updated.")
                    st.rerun()
        else:
            st.info("Add an ingredient to start tracking stock.")

    with right.container(border=True):
        st.subheader("Current Inventory")
        with get_conn() as conn:
            rows=conn.execute("""SELECT ingredient_id,ingredient_name,quantity,unit,minimum_stock,updated_at
                                 FROM ingredients ORDER BY ingredient_name""").fetchall()
        if rows:
            df=pd.DataFrame([dict(r) for r in rows])
            df["Status"]=df.apply(lambda x:"LOW STOCK" if x["quantity"]<=x["minimum_stock"] else "In Stock",axis=1)
            st.dataframe(df,use_container_width=True,hide_index=True)
        else:
            st.info("No ingredients have been added yet.")


def render_purchases_tab(current_user_id,get_conn,log_activity):
    left,right=st.columns(2)
    with left.container(border=True):
        st.subheader("Add Supplier")
        name=st.text_input("Supplier name",key="supplier_name")
        phone=st.text_input("Contact number",key="supplier_phone")
        email=st.text_input("Email address",key="supplier_email")
        address=st.text_input("Address",key="supplier_address")
        if st.button("Save Supplier",type="primary"):
            if not name.strip():
                st.warning("Enter a supplier name.")
            else:
                with get_conn() as conn:
                    conn.execute("INSERT INTO suppliers(supplier_name,contact_number,email,address) VALUES(?,?,?,?)",(name.strip(),phone.strip(),email.strip(),address.strip()))
                log_activity(current_user_id,"Added Supplier",name.strip())
                st.success("Supplier saved.")
                st.rerun()
        st.divider()
        st.subheader("Supplier List")
        with get_conn() as conn:
            sups=conn.execute("SELECT supplier_name,contact_number,email FROM suppliers ORDER BY supplier_name").fetchall()
        if sups:
            st.dataframe(pd.DataFrame([dict(r) for r in sups]),use_container_width=True,hide_index=True)
        else:
            st.info("No suppliers recorded.")

    with right.container(border=True):
        st.subheader("Record Restock Purchase")
        with get_conn() as conn:
            sups=conn.execute("SELECT supplier_id,supplier_name FROM suppliers ORDER BY supplier_name").fetchall()
            ings=conn.execute("SELECT ingredient_id,ingredient_name,unit FROM ingredients ORDER BY ingredient_name").fetchall()
        if sups and ings:
            smap={r["supplier_name"]:r["supplier_id"] for r in sups}
            imap={f'{r["ingredient_name"]} ({r["unit"]})':r["ingredient_id"] for r in ings}
            supplier=st.selectbox("Supplier",list(smap))
            ingredient=st.selectbox("Ingredient",list(imap))
            quantity=st.number_input("Quantity purchased",min_value=0.01,value=10.0)
            cost=st.number_input("Cost per unit (₱)",min_value=0.0,value=50.0)
            total=quantity*cost
            st.metric("Purchase total",f"₱{total:,.2f}")
            if st.button("Record Purchase & Add Stock",type="primary"):
                with get_conn() as conn:
                    cur=conn.execute("INSERT INTO purchases(supplier_id,user_id,total_amount,status) VALUES(?,?,?,'Received')",(smap[supplier],current_user_id,total))
                    purchase_id=cur.lastrowid
                    iid=imap[ingredient]
                    conn.execute("INSERT INTO purchase_items(purchase_id,ingredient_id,quantity,unit_cost,subtotal) VALUES(?,?,?,?,?)",(purchase_id,iid,quantity,cost,total))
                    conn.execute("UPDATE ingredients SET quantity=quantity+?,updated_at=CURRENT_TIMESTAMP WHERE ingredient_id=?",(quantity,iid))
                    conn.execute("INSERT INTO stock_movements(ingredient_id,user_id,movement_type,quantity,reason) VALUES(?,?,'Stock In',?,?)",(iid,current_user_id,quantity,f"Purchase #{purchase_id} from {supplier}"))
                log_activity(current_user_id,"Recorded Purchase",f"{ingredient}: +{quantity:g}")
                st.success("Purchase saved and stock increased.")
                st.rerun()
        else:
            st.info("Add at least one supplier and one ingredient first.")
