"""Streamlit bulk import controls."""
import csv
import io

import pandas as pd
import streamlit as st

from inventory_import import FIELDS, import_batch, validate_csv


def render_import(connect, clear_cache):
    with st.expander("Bulk CSV import", expanded=False):
        st.caption("CSV validate karo, preview dekho, phir explicitly MySQL mein import karo.")
        kind = st.radio("Import type", list(FIELDS), horizontal=True, key="bulk_kind")
        template = io.StringIO()
        csv.writer(template).writerow(FIELDS[kind])
        st.download_button("Download CSV template", template.getvalue(),
                           kind.lower() + "_template.csv", "text/csv")
        upload = st.file_uploader("Choose UTF-8 CSV", type="csv", key="bulk_" + kind)
        if kind == "Transactions":
            st.info("Transactions stock ko update karengi. Rows date ke order mein rakho. Products pehle database mein hone chahiye.")
        else:
            st.caption("New product IDs only. Existing products overwrite nahi honge. Stock opening balance hai.")
        if upload is None:
            return
        try:
            rows = validate_csv(upload.getvalue(), kind)
        except (ValueError, csv.Error) as exc:
            st.error(f"CSV validation failed: {exc}")
            return
        st.success(f"{len(rows)} clean rows ready for import.")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        confirm = st.checkbox("I confirm these rows should be saved to MySQL", key="confirm_bulk_" + kind)
        if st.button("Import to MySQL", disabled=not confirm, key="run_bulk_" + kind):
            try:
                count = import_batch(connect, kind, rows)
                clear_cache()
                st.session_state["bulk_result"] = f"{count} rows imported successfully."
                st.rerun()
            except Exception as exc:
                st.error(f"Import failed. Batch save nahi hua. {exc}")
    if st.session_state.get("bulk_result"):
        st.success(st.session_state.pop("bulk_result"))
