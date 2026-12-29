"""Functional Streamlit views for persistent inventory administration."""
import pandas as pd
import streamlit as st
import inventory_admin as admin


def action(callback, *args):
    try:
        callback(*args)
    except Exception as exc:
        st.error(str(exc))
        return
    st.session_state["admin_notice"] = "Changes saved."
    st.rerun()


def choose(label, rows, key, title, widget_key):
    names = {row[key]: row[title] for row in rows}
    return st.selectbox(label, list(names), format_func=lambda value: f"{names[value]} ({value})", key=widget_key)


def render(page, products, connect, clear_cache):
    if page not in ("Suppliers", "Warehouses", "Purchase Orders", "Settings"):
        return
    if st.session_state.pop("admin_notice", None):
        st.success("Changes saved.")
    tables = {
        "Suppliers": ("suppliers",),
        "Warehouses": ("warehouses", "warehouse_stock"),
        "Purchase Orders": ("suppliers", "warehouses", "purchase_orders"),
        "Settings": ("app_settings",),
    }
    data = admin.records(connect, tables[page])

    def save(fn, *args):
        def run():
            fn(connect, *args)
            clear_cache()
        action(run)

    if page == "Suppliers":
        st.subheader("Supplier directory")
        st.dataframe(pd.DataFrame(data["suppliers"]), hide_index=True)
        with st.form("supplier_create"):
            name = st.text_input("Supplier name", max_chars=150)
            contact = st.text_input("Contact details", max_chars=200)
            if st.form_submit_button("Add supplier"):
                save(admin.save_supplier, name, contact)
        if data["suppliers"]:
            sid = choose("Select supplier", data["suppliers"], "supplier_id", "name", "supplier_select")
            row = next(r for r in data["suppliers"] if r["supplier_id"] == sid)
            with st.form(f"supplier_edit_{sid}"):
                name = st.text_input("Supplier name", row["name"])
                contact = st.text_input("Contact details", row["contact"])
                if st.form_submit_button("Save supplier"):
                    save(admin.save_supplier, name, contact, sid)
            confirm = st.checkbox("Confirm supplier deletion")
            if st.button("Delete supplier", disabled=not confirm):
                save(admin.delete_entity, "supplier", sid)
            st.caption("Suppliers linked to purchase orders cannot be deleted.")

    elif page == "Warehouses":
        st.subheader("Warehouse capacity")
        used = {}
        for row in data["warehouse_stock"]:
            wid = row["warehouse_id"]
            used[wid] = used.get(wid, 0) + row["quantity"]
        for row in data["warehouses"]:
            st.progress(min(1.0, used.get(row["warehouse_id"], 0) / row["capacity"]),
                        text=f"{row['name']}: {used.get(row['warehouse_id'], 0)} / {row['capacity']} units")
        with st.form("warehouse_create"):
            name = st.text_input("Warehouse name", max_chars=150)
            capacity = st.number_input("Capacity in units", min_value=1, value=1000, step=1)
            if st.form_submit_button("Add warehouse"):
                save(admin.save_warehouse, name, capacity)
        if data["warehouses"]:
            wid = choose("Select warehouse", data["warehouses"], "warehouse_id", "name", "warehouse_select")
            row = next(r for r in data["warehouses"] if r["warehouse_id"] == wid)
            with st.form(f"warehouse_edit_{wid}"):
                name = st.text_input("Warehouse name", row["name"])
                capacity = st.number_input("Capacity in units", min_value=1, value=row["capacity"], step=1)
                if st.form_submit_button("Save warehouse"):
                    save(admin.save_warehouse, name, capacity, wid)
            confirm = st.checkbox("Confirm warehouse deletion")
            if st.button("Delete warehouse", disabled=not confirm):
                save(admin.delete_entity, "warehouse", wid)
        st.subheader("Stock allocation")
        st.caption("Allocate existing global stock to warehouses. Use a negative quantity to release it back to unallocated stock before a sale.")
        st.dataframe(pd.DataFrame(data["warehouse_stock"]), hide_index=True)
        if data["warehouses"] and not products.empty:
            with st.form("allocation"):
                wid = choose("Warehouse", data["warehouses"], "warehouse_id", "name", "allocation_warehouse")
                pid = st.selectbox("Product", products["product_id"].tolist())
                delta = st.number_input("Quantity change", value=1, step=1)
                if st.form_submit_button("Apply allocation"):
                    save(admin.allocate, pid, wid, delta)

    elif page == "Purchase Orders":
        st.subheader("Purchase orders")
        orders = data["purchase_orders"]
        st.dataframe(pd.DataFrame(orders), hide_index=True)
        if not data["suppliers"] or not data["warehouses"] or products.empty:
            st.info("Create a supplier, warehouse and product before creating an order.")
            return
        def order_fields(prefix, existing=None):
            existing = existing or {}
            def selected(label, rows, key, title):
                ids = [r[key] for r in rows]
                index = ids.index(existing[key]) if existing.get(key) in ids else 0
                names = {r[key]: r[title] for r in rows}
                return st.selectbox(label, ids, index=index, format_func=lambda v: f"{names[v]} ({v})", key=prefix+key)
            sid = selected("Supplier", data["suppliers"], "supplier_id", "name")
            wid = selected("Destination warehouse", data["warehouses"], "warehouse_id", "name")
            pid = selected("Product", products.to_dict("records"), "product_id", "product_name")
            qty = st.number_input("Quantity", min_value=1, value=int(existing.get("quantity", 1)), step=1, key=prefix+"qty")
            price = st.number_input("Unit price", min_value=0.0, value=float(existing.get("unit_price", 0)), key=prefix+"price")
            return sid, wid, pid, qty, price
        with st.form("order_create"):
            fields = order_fields("new_")
            if st.form_submit_button("Create draft order"):
                save(admin.create_order, *fields)
        if orders:
            ids = [r["order_id"] for r in orders]
            oid = st.selectbox("Order ID", ids)
            order = next(r for r in orders if r["order_id"] == oid)
            st.write("Status:", order["status"])
            if order["status"] == "draft":
                with st.form(f"order_edit_{oid}"):
                    fields = order_fields(f"edit_{oid}_", order)
                    if st.form_submit_button("Save draft"):
                        save(admin.edit_order, oid, *fields)
            actions = {"draft": ["order", "cancel"], "ordered": ["receive", "cancel"]}
            for verb in actions.get(order["status"], []):
                if st.button(verb.capitalize(), key=f"order_{oid}_{verb}"):
                    save(admin.order_action, oid, verb)
            st.caption("Receiving adds stock to the destination warehouse and creates a restock ledger entry.")

    elif page == "Settings":
        settings = {r["setting_key"]: r["setting_value"] for r in data["app_settings"]}
        currencies = ["INR", "PKR", "USD"]
        current = settings.get("currency", "INR")
        with st.form("settings_form"):
            currency = st.selectbox("Display currency", currencies, index=currencies.index(current) if current in currencies else 0)
            sound = st.toggle("Low-stock sound alert", value=settings.get("sound") == "1")
            if st.form_submit_button("Save settings"):
                save(admin.save_settings, currency, sound)
        st.caption("Currency changes display labels only. It does not convert prices. Browser audio playback may require interaction.")
