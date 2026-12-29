"""GODOWN contextual AI workflows. Reports never mutate inventory."""
import hashlib
import json

import pandas as pd
import streamlit as st

from ai_module.providers import TASKS, generate_report


def snapshot_for(products, sales):
    fields = ["product_id", "category", "stock", "reorder_level", "lead_time_days", "units_sold", "status"]
    subset = products.sort_values(["risk_score", "product_id"], ascending=[False, True]).head(100)
    records = subset[fields].copy()
    for field in ("stock", "reorder_level", "lead_time_days", "units_sold"):
        records[field] = records[field].fillna(0).astype(int)
    sales_rows, daily_rows = [], []
    if not sales.empty:
        enriched = sales.merge(products[["product_id", "category"]], on="product_id")
        enriched["revenue"] = enriched["quantity"] * enriched["unit_price"]
        totals = enriched.groupby("category")[["quantity", "revenue"]].sum()
        sales_rows = [{"category": str(k), "units_sold": int(v["quantity"]),
                       "revenue": round(float(v["revenue"]), 2)} for k, v in totals.iterrows()]
        daily = enriched.groupby(enriched["date"].dt.date)[["quantity", "revenue"]].sum().tail(90)
        daily_rows = [{"date": str(k), "units_sold": int(v["quantity"]),
                       "revenue": round(float(v["revenue"]), 2)} for k, v in daily.iterrows()]
    return {"total_products": len(products), "included_products": len(records),
            "products": records.to_dict("records"), "sales_by_category": sales_rows, "daily_sales": daily_rows,
            "critical_count": int(products["status"].eq("Critical").sum()),
            "reorder_count": int(products["status"].ne("Healthy").sum())}


def signature(snapshot, days):
    return hashlib.sha256(json.dumps([snapshot, days], sort_keys=True, default=str).encode()).hexdigest()


def display(report):
    st.caption("Provider: " + report["provider"] + " · AI suggestions require review.")
    st.write(report["summary"])
    if report["actions"]:
        st.dataframe(pd.DataFrame(report["actions"]), hide_index=True, width="stretch")


def set_auto_enabled():
    st.session_state["godown_auto_ai"] = st.session_state.get("godown_auto_toggle", False)


def set_auto_tasks():
    st.session_state["godown_auto_tasks"] = list(st.session_state.get("godown_task_toggle", []))


def run_auto(snapshot, days):
    # Discard reports and errors saved by earlier provider versions.
    if st.session_state.get("godown_provider_revision") != "gemini_only_v1":
        for key in list(st.session_state):
            if (key.startswith("godown_auto_") and key.endswith(("_attempt", "_report", "_error"))) or key.startswith("godown_context_") or key == "godown_manual_report":
                del st.session_state[key]
        st.session_state["godown_provider_revision"] = "gemini_only_v1"
    if not st.session_state.get("godown_auto_ai", False) or not snapshot["products"]:
        return
    sig = signature(snapshot, days)
    for task in st.session_state.get("godown_auto_tasks", ["Operations brief"]):
        key = "godown_auto_" + task
        if st.session_state.get(key + "_attempt") == sig:
            continue
        st.session_state[key + "_attempt"] = sig
        try:
            st.session_state[key + "_report"] = generate_report(task, snapshot, days)
            st.session_state.pop(key + "_error", None)
        except ValueError as exc:
            st.session_state[key + "_error"] = str(exc)
            st.session_state.pop(key + "_report", None)

def insights(snapshot, days):
    st.subheader("AI Insights")
    st.caption("Reports send up to 100 prioritized product records and sales totals to the selected AI provider.")
    provider = "Gemini"
    st.caption("AI provider: Gemini")
    task = st.selectbox("Report type", list(TASKS))
    if st.button("Generate report", disabled=not snapshot["products"]):
        try:
            with st.spinner("Generating report…"):
                report = generate_report(task, snapshot, days, provider=provider)
            st.session_state["godown_manual_report"] = (signature(snapshot, days), task, provider, report)
        except ValueError as exc:
            st.error(str(exc))
    saved = st.session_state.get("godown_manual_report")
    if saved and saved[:3] == (signature(snapshot, days), task, provider):
        display(saved[3])
    st.divider()
    st.checkbox("Auto-generate reports when data changes",
                value=st.session_state.get("godown_auto_ai", False),
                key="godown_auto_toggle", on_change=set_auto_enabled,
                help="Runs on app refresh in this browser session. Each selected report makes an AI request and may incur charges.")
    st.multiselect("Automatic reports", list(TASKS),
                   default=st.session_state.get("godown_auto_tasks", ["Operations brief"]),
                   key="godown_task_toggle", on_change=set_auto_tasks)
    if st.session_state.get("godown_auto_ai"):
        for task_name in st.session_state.get("godown_auto_tasks", ["Operations brief"]):
            key = "godown_auto_" + task_name
            st.markdown("**" + task_name + "**")
            if st.session_state.get(key + "_error"):
                st.warning(st.session_state[key + "_error"])
            elif st.session_state.get(key + "_report"):
                display(st.session_state[key + "_report"])
        if st.button("Retry automatic reports"):
            for task_name in st.session_state.get("godown_auto_tasks", ["Operations brief"]):
                st.session_state.pop("godown_auto_" + task_name + "_attempt", None)
            st.rerun()

def contextual(page, snapshot, days):
    tasks = {"Dashboard": "Operations brief", "Inventory": "Data quality", "Sales": "Sales analysis",
             "Transactions": "Data quality", "Purchase Orders": "Purchasing brief", "Warehouses": "Replenishment"}
    if page not in tasks:
        return
    task = tasks[page]
    with st.expander("GODOWN AI · " + task):
        st.caption("Generates a review draft from inventory and sales summaries.")
        key = "godown_context_" + page
        if st.button("Generate AI draft", key=key, disabled=not snapshot["products"]):
            try:
                with st.spinner("Generating draft…"):
                    report = generate_report(task, snapshot, days)
                st.session_state[key + "_report"] = (signature(snapshot, days), report)
            except ValueError as exc:
                st.error(str(exc))
        saved = st.session_state.get(key + "_report")
        if saved and saved[0] == signature(snapshot, days):
            display(saved[1])
        if st.session_state.get("godown_auto_ai") and task in st.session_state.get("godown_auto_tasks", []):
            auto_key = "godown_auto_" + task
            if st.session_state.get(auto_key + "_error"):
                st.warning(st.session_state[auto_key + "_error"])
            elif st.session_state.get(auto_key + "_report"):
                st.markdown("**Latest automatic report**")
                display(st.session_state[auto_key + "_report"])