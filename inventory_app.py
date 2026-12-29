import json
import uuid
import io
import math
import struct
import wave
import urllib.error
import urllib.request
from datetime import date, timedelta

import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

from ai_module.replenishment import enrich_inventory
from ui_ai import snapshot_for, run_auto, insights, contextual
from inventory_stock import change_transaction
import inventory_admin as admin
from inventory_schema import prepare_existing_tables, product_charset, ensure_transaction_relation
from ui_admin import render as render_admin
from ui_import import render_import
from ui_3d import inject_theme, splash, nav, background_3d, page_header, dashboard_3d, auto_mysql

load_dotenv(Path(__file__).with_name(".env"))

try:
    import mysql.connector
except ImportError:
    mysql = None


st.set_page_config(page_title="GODOWN", page_icon="📦", layout="wide")

@st.cache_data
def sample_data():
    rng = np.random.default_rng(42)
    products = pd.DataFrame(
        [
            ["P001", "Wireless Mouse", "Accessories", 180, 35, 7, 650],
            ["P002", "Mechanical Keyboard", "Accessories", 75, 20, 10, 2200],
            ["P003", "USB-C Hub", "Accessories", 42, 25, 14, 1450],
            ["P004", "27-inch Monitor", "Displays", 28, 10, 12, 18500],
            ["P005", "Laptop Stand", "Furniture", 16, 18, 8, 3200],
            ["P006", "Webcam HD", "Accessories", 60, 15, 9, 4200],
            ["P007", "Noise Cancelling Headset", "Audio", 34, 12, 14, 7800],
            ["P008", "External SSD 1TB", "Storage", 21, 8, 18, 9200],
            ["P009", "Power Bank 20K", "Power", 95, 22, 10, 2800],
            ["P010", "Desk Lamp", "Furniture", 48, 16, 6, 1800],
        ],
        columns=["product_id", "product_name", "category", "stock", "reorder_level", "lead_time_days", "unit_price"],
    )
    rows = []
    start = date.today() - timedelta(days=89)
    for i in range(90):
        day = start + timedelta(days=i)
        for _, p in products.iterrows():
            sales = int(rng.poisson(max(1.5, p.stock / 35)))
            returns = int(rng.binomial(max(sales, 1), 0.025))
            rows.append([day, p.product_id, "sale", max(0, sales - returns), p.unit_price])
            if i % 30 == 0:
                rows.append([day, p.product_id, "restock", int(p.reorder_level * 2.5), p.unit_price])
    transactions = pd.DataFrame(rows, columns=["date", "product_id", "type", "quantity", "unit_price"])
    transactions["date"] = pd.to_datetime(transactions["date"])
    return products, transactions


def load_csv(uploaded, expected):
    if uploaded is None:
        return None
    frame = pd.read_csv(uploaded)
    missing = set(expected) - set(frame.columns)
    if missing:
        st.error(f"CSV mein ye columns missing hain: {', '.join(sorted(missing))}")
        return None
    return frame


def mysql_config():
    try:
        settings = st.secrets["mysql"]
        return {
            "host": settings.get("host", "localhost"),
            "port": int(settings.get("port", 3306)),
            "user": settings.get("user", "root"),
            "password": settings.get("password", ""),
            "database": settings.get("database", "inventory_db"),
        }
    except Exception:
        return None


def mysql_connection():
    if mysql is None:
        raise RuntimeError("mysql-connector-python install nahi hai. Run: pip install mysql-connector-python")
    config = mysql_config()
    if not config:
        raise RuntimeError(".streamlit/secrets.toml mein MySQL settings add karo.")
    return mysql.connector.connect(**config)


def initialize_mysql_schema(seed=False):
    products_seed, transactions_seed = sample_data()
    conn = mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                product_id VARCHAR(20) PRIMARY KEY,
                product_name VARCHAR(150) NOT NULL,
                category VARCHAR(100) NOT NULL,
                stock INT NOT NULL DEFAULT 0,
                reorder_level INT NOT NULL DEFAULT 0,
                lead_time_days INT NOT NULL DEFAULT 7,
                unit_price DECIMAL(12,2) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )
        prepare_existing_tables(cursor)
        charset = product_charset(cursor)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id INT AUTO_INCREMENT PRIMARY KEY,
                transaction_date DATE NOT NULL,
                product_id VARCHAR(20) NOT NULL,
                type ENUM('sale', 'restock', 'return') NOT NULL,
                quantity INT NOT NULL,
                unit_price DECIMAL(12,2) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_transactions_date (transaction_date),
                INDEX idx_transactions_product (product_id),
                CONSTRAINT fk_transactions_product FOREIGN KEY (product_id) REFERENCES products(product_id)
            ) ENGINE=InnoDB
            """ + charset
        )
        ensure_transaction_relation(cursor)
        if seed:
            cursor.execute("SELECT COUNT(*) FROM products")
            empty_catalog = cursor.fetchone()[0] == 0
            if empty_catalog:
                cursor.executemany(
                    "INSERT INTO products (product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    list(products_seed.itertuples(index=False, name=None)),
                )
            cursor.execute("SELECT COUNT(*) FROM transactions")
            if cursor.fetchone()[0] == 0 and empty_catalog:
                rows = [
                    (row.date.date() if hasattr(row.date, "date") else row.date, row.product_id, row.type, int(row.quantity), float(row.unit_price))
                    for row in transactions_seed.itertuples(index=False)
                ]
                cursor.executemany(
                    "INSERT INTO transactions (transaction_date, product_id, type, quantity, unit_price) VALUES (%s,%s,%s,%s,%s)",
                    rows,
                )
        conn.commit()
        load_mysql_data.clear()
    finally:
        cursor.close()
        conn.close()
    admin.initialize(mysql_connection)


@st.cache_data(ttl=30, max_entries=1, show_spinner=False)
def load_mysql_data():
    conn = mysql_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price FROM products")
        products = pd.DataFrame(cursor.fetchall(), columns=[column[0] for column in cursor.description])
        cursor.execute("SELECT transaction_id, transaction_date AS date, product_id, type, quantity, unit_price FROM transactions ORDER BY transaction_date DESC, transaction_id DESC")
        transactions = pd.DataFrame(cursor.fetchall(), columns=[column[0] for column in cursor.description])
        products["unit_price"] = pd.to_numeric(products["unit_price"])
        transactions["unit_price"] = pd.to_numeric(transactions["unit_price"])
        transactions["date"] = pd.to_datetime(transactions["date"], errors="coerce")
        return products, transactions, uuid.uuid4().hex
    finally:
        cursor.close()
        conn.close()


@st.cache_data(ttl=30, show_spinner=False)
def load_preferences():
    return admin.settings(mysql_connection)


def clear_caches():
    load_mysql_data.clear()
    load_preferences.clear()


def execute_mysql(query, params=()):
    conn = mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        conn.commit()
        load_mysql_data.clear()
    finally:
        cursor.close()
        conn.close()


def create_product(product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price):
    execute_mysql(
        "INSERT INTO products (product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (product_id.strip(), product_name.strip(), category.strip(), int(stock), int(reorder_level), int(lead_time_days), float(unit_price)),
    )


def update_product(product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price):
    admin.edit_product(mysql_connection, product_id, product_name, category, int(stock), int(reorder_level), int(lead_time_days), float(unit_price))
    load_mysql_data.clear()


def delete_product(product_id):
    admin.delete_product(mysql_connection, product_id)
    load_mysql_data.clear()


def create_transaction(transaction_date, product_id, transaction_type, quantity, unit_price):
    change_transaction(mysql_connection, "create", date=transaction_date, product_id=product_id, kind=transaction_type, quantity=quantity, price=unit_price)
    load_mysql_data.clear()


def update_transaction(transaction_id, transaction_date, product_id, transaction_type, quantity, unit_price):
    change_transaction(mysql_connection, "update", transaction_id=int(transaction_id), date=transaction_date, product_id=product_id, kind=transaction_type, quantity=quantity, price=unit_price)
    load_mysql_data.clear()


def delete_transaction(transaction_id):
    change_transaction(mysql_connection, "delete", transaction_id=int(transaction_id))
    load_mysql_data.clear()


@st.cache_data(ttl=60, max_entries=3, show_spinner=False)
def build_metrics(days, revision, _products, _transactions):
    # The revision changes on each database fetch, avoiding repeated DataFrame hashing.
    products, recent, sales = enrich_inventory(_products, _transactions, days)
    return products, recent, sales, snapshot_for(products, sales)


def money(value):
    currency = load_preferences().get("currency", "INR")
    return f"{ {'INR': '₹', 'PKR': 'Rs ', 'USD': '$'}.get(currency, currency + ' ') }{value:,.0f}"


@st.cache_data(show_spinner=False)
def alert_tone():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(22050)
        sound.writeframes(b"".join(struct.pack("<h", int(3500 * math.sin(2 * math.pi * 660 * i / 22050)))
                                   for i in range(3307)))
    return buffer.getvalue()


def notification_config():
    try:
        settings = st.secrets["notifications"]
        return {
            "mailer_url": settings.get("mailer_url", "http://localhost:3001"),
        }
    except Exception:
        return None


def send_low_stock_notification(products, recipient):
    config = notification_config()
    if not config or not recipient.strip():
        raise RuntimeError("Notification recipient email enter karo.")
    alerts = products[products["status"] != "Healthy"].copy()
    payload = {
        "to": recipient.strip(),
        "generatedAt": pd.Timestamp.now().strftime("%d %b %Y, %I:%M %p"),
        "products": [
            {
                "name": row.product_name,
                "status": row.status,
                "stock": int(row.stock),
                "reorderPoint": round(float(row.reorder_point), 1),
                "suggestedOrder": "See GODOWN AI Insights",
            }
            for row in alerts.itertuples()
        ],
    }
    request = urllib.request.Request(
        f"{config['mailer_url'].rstrip('/')}/send-low-stock",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not result.get("success"):
            raise RuntimeError(result.get("message", "Mailer service failed"))
        return result
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("message", "Mailer service rejected the request.")
        except Exception:
            detail = "Mailer service rejected the request."
        raise RuntimeError(detail) from exc
    except TimeoutError as exc:
        raise RuntimeError("Email request timed out. Node terminal mein SMTP result check karo before retrying.") from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise RuntimeError("Email request timed out. Node terminal mein SMTP result check karo before retrying.") from exc
        raise RuntimeError("Mailer service reachable nahi hai. Node service start karo.") from exc


def notification_status(job_id):
    config = notification_config()
    with urllib.request.urlopen(f"{config['mailer_url'].rstrip('/')}/jobs/{job_id}", timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))["status"]


inject_theme()
splash()
products, transactions, data_revision = auto_mysql(mysql_config, mysql_connection, initialize_mysql_schema, load_mysql_data)

with st.sidebar:
    page = nav()
    st.divider()
    lookback = st.selectbox("Sales analysis period", [30, 60, 90], index=2, format_func=lambda x: f"Last {x} days")
    st.divider()
    st.subheader("Database")
    st.caption("MySQL connected")
    if st.button("Refresh database data", help="Reload changes made outside GODOWN."):
        clear_caches()
        build_metrics.clear()
        st.rerun()
    st.divider()
    st.subheader("Notifications")
    notification_recipient = st.text_input("Alert recipient email", placeholder="you@example.com", help="Email report bhejne se pehle address explicitly enter karo.")
    st.caption("Mailer service: http://localhost:3001")
    st.divider()
    st.caption("Bulk CSV import: Manage Data page.")

products, recent, sales, ai_snapshot = build_metrics(lookback, data_revision, products, transactions)

critical = int((products["status"] == "Critical").sum())
reorder = int((products["status"] != "Healthy").sum())

if load_preferences().get("sound") == "1" and reorder:
    alert_signature = tuple(sorted(products.loc[products["status"] != "Healthy", "product_id"].astype(str)))
    if st.session_state.get("last_alert_signature") != alert_signature:
        st.audio(alert_tone(), format="audio/wav", autoplay=True)
        st.session_state["last_alert_signature"] = alert_signature
elif "last_alert_signature" in st.session_state:
    del st.session_state["last_alert_signature"]

run_auto(ai_snapshot, lookback)
background_3d(products)

with st.container(key=f"page_{page.lower().replace(' ', '_')}"):
    page_header(page)
    if page == "Dashboard":
        dashboard_3d(products, sales, money)
        st.markdown("### Business overview")
        st.markdown('<p class="section-note">A quick read of stock health and the products driving demand.</p>', unsafe_allow_html=True)
        alert_col, action_col = st.columns([3, 1])
        with alert_col:
            if reorder:
                st.warning(f"{reorder} SKU(s) need attention — {critical} critical stock alerts detected.")
            else:
                st.success("All SKUs are currently above their reorder thresholds.")
        with action_col:
            if st.button("Email low-stock report", width="stretch"):
                if not notification_recipient.strip():
                    st.error("Pehle alert recipient email enter karo.")
                else:
                    try:
                        result = send_low_stock_notification(products, notification_recipient)
                        if "jobId" in result:
                            st.session_state["mail_job_id"] = result["jobId"]
                            st.success("Email queued for delivery.")
                        else:
                            st.success("Mail service accepted the request.")
                    except Exception as exc:
                        st.error(str(exc))
            if st.session_state.get("mail_job_id"):
                if st.button("Check email status", width="stretch"):
                    try:
                        status = notification_status(st.session_state["mail_job_id"])
                        if status == "sent":
                            st.success("SMTP accepted the email.")
                            del st.session_state["mail_job_id"]
                        elif status == "failed":
                            st.error("Email failed. Check the Node terminal for the SMTP error.")
                            del st.session_state["mail_job_id"]
                        else:
                            st.info("Email is still queued.")
                    except Exception:
                        st.warning("Email status unavailable. The mailer may have restarted.")
        left, right = st.columns([1.15, 1])
        with left:
            st.subheader("Stock status by category")
            category_status = pd.crosstab(products["category"], products["status"])
            st.bar_chart(category_status)
        with right:
            st.subheader("Top products by sales")
            top_sales = sales.groupby("product_id", as_index=False)["quantity"].sum().merge(products[["product_id", "product_name"]], on="product_id")
            top_sales = top_sales.sort_values("quantity", ascending=False).head(8).set_index("product_name")
            st.bar_chart(top_sales["quantity"])
        st.subheader("Replenishment alerts")
        rec = products[products["status"] != "Healthy"][["product_name", "status", "stock", "reorder_point", "daily_demand"]].sort_values("reorder_point", ascending=False)
        if rec.empty:
            st.success("All products are sufficiently stocked.")
        else:
            st.dataframe(rec, width="stretch", hide_index=True, column_config={"daily_demand": st.column_config.NumberColumn("Avg daily demand", format="%.1f"), "reorder_point": st.column_config.NumberColumn("Reorder point", format="%.0f")})

    if page == "Inventory":
        st.subheader("Inventory table")
        st.markdown('<p class="section-note">Use the status filter to focus on urgent replenishment decisions.</p>', unsafe_allow_html=True)
        status_filter = st.multiselect("Filter status", ["Critical", "Reorder Soon", "Healthy"], default=["Critical", "Reorder Soon", "Healthy"])
        view = products[products["status"].isin(status_filter)].copy()
        st.dataframe(view[["product_id", "product_name", "category", "stock", "reorder_level", "reorder_point", "status", "inventory_value"]], width="stretch", hide_index=True, column_config={"inventory_value": st.column_config.NumberColumn("Inventory value", format="%.0f"), "reorder_point": st.column_config.NumberColumn("Reorder point", format="%.0f")})
        st.download_button("Download inventory report", view.to_csv(index=False).encode("utf-8"), "inventory_report.csv", "text/csv")

    if page == "Sales":
        st.subheader(f"Sales performance — last {lookback} days")
        st.markdown('<p class="section-note">Track demand momentum and compare category contribution.</p>', unsafe_allow_html=True)
        daily = sales.groupby("date", as_index=False).agg(units_sold=("quantity", "sum"), revenue=("unit_price", lambda x: 0))
        revenue = sales.assign(revenue=sales["quantity"] * sales["unit_price"]).groupby("date", as_index=False)["revenue"].sum()
        daily = daily.drop(columns="revenue").merge(revenue, on="date", how="left").set_index("date")
        st.line_chart(daily[["units_sold", "revenue"]])
        a, b = st.columns(2)
        with a:
            by_category = sales.merge(products[["product_id", "category"]], on="product_id").groupby("category")["quantity"].sum().sort_values(ascending=False)
            st.write("**Units sold by category**")
            st.bar_chart(by_category)
        with b:
            product_sales = sales.groupby("product_id")["quantity"].sum().sort_values(ascending=False).head(10).to_frame("units_sold").merge(products[["product_id", "product_name"]], left_index=True, right_on="product_id").set_index("product_name")
            st.write("**Top 10 products**")
            st.dataframe(product_sales[["units_sold"]], width="stretch")

    if page == "Transactions":
        st.subheader("Stock transactions")
        st.markdown('<p class="section-note">The full movement ledger behind the dashboard metrics.</p>', unsafe_allow_html=True)
        transaction_view = transactions.sort_values("date", ascending=False).copy()
        st.dataframe(transaction_view, width="stretch", hide_index=True)
        st.download_button("Download transactions", transaction_view.to_csv(index=False).encode("utf-8"), "transactions.csv", "text/csv")

    if page == "Manage Data":
        st.markdown("### CRUD workspace")
        st.markdown('<p class="section-note">Manage products and stock transactions directly in your MySQL database.</p>', unsafe_allow_html=True)
        render_import(mysql_connection, clear_caches)
        crud_area = st.radio("Workspace", ["Product catalog", "Transaction ledger"], horizontal=True)
        if crud_area == "Product catalog":
            product_ids = products["product_id"].astype(str).tolist()
            product_action = st.radio("Product action", ["Create product", "Update product", "Delete product"], horizontal=True)
            if product_action == "Create product":
                with st.form("create_product_form", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    with c1:
                        new_product_id = st.text_input("Product ID", placeholder="P011")
                        new_product_name = st.text_input("Product name")
                        new_category = st.text_input("Category", value="Accessories")
                        new_stock = st.number_input("Opening stock", min_value=0, value=0, step=1)
                    with c2:
                        new_reorder = st.number_input("Reorder level", min_value=0, value=10, step=1)
                        new_lead_time = st.number_input("Lead time (days)", min_value=1, value=7, step=1)
                        new_price = st.number_input("Unit price", min_value=0.0, value=0.0, step=100.0)
                    create_product_submit = st.form_submit_button("Create product", width="stretch")
                if create_product_submit:
                    if not new_product_id.strip() or not new_product_name.strip() or not new_category.strip():
                        st.error("Product ID, name aur category required hain.")
                    else:
                        try:
                            create_product(new_product_id, new_product_name, new_category, new_stock, new_reorder, new_lead_time, new_price)
                            st.success(f"Product {new_product_id.upper()} create ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Product create nahi hua: {exc}")

            if product_action == "Update product":
                product_ids = products["product_id"].astype(str).tolist()
                if not product_ids:
                    st.info("No products available.")
                else:
                    selected_product_id = st.selectbox("Select product", product_ids, key="update_product_select")
                    selected_product = products.loc[products["product_id"].astype(str).eq(selected_product_id)].iloc[0]
                    with st.form("update_product_form"):
                        u1, u2 = st.columns(2)
                        with u1:
                            edit_product_name = st.text_input("Product name", value=str(selected_product["product_name"]))
                            edit_category = st.text_input("Category", value=str(selected_product["category"]))
                            edit_stock = st.number_input("Stock", min_value=0, value=int(selected_product["stock"]), step=1)
                        with u2:
                            edit_reorder = st.number_input("Reorder level", min_value=0, value=int(selected_product["reorder_level"]), step=1)
                            edit_lead_time = st.number_input("Lead time (days)", min_value=1, value=int(selected_product["lead_time_days"]), step=1)
                            edit_price = st.number_input("Unit price", min_value=0.0, value=float(selected_product["unit_price"]), step=100.0)
                        update_product_submit = st.form_submit_button("Save product changes", width="stretch")
                    if update_product_submit:
                        try:
                            update_product(selected_product_id, edit_product_name, edit_category, edit_stock, edit_reorder, edit_lead_time, edit_price)
                            st.success("Product update ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Product update nahi hua: {exc}")

            if product_action == "Delete product":
                if product_ids:
                    delete_product_id_value = st.selectbox("Select product to delete", product_ids, key="delete_product_select")
                    st.warning("Linked transactions, orders ya warehouse records wale products delete nahi honge. History preserve rahegi.")
                    confirm_product_delete = st.checkbox("I understand this action cannot be undone", key="confirm_product_delete")
                    if st.button("Delete product", type="primary", disabled=not confirm_product_delete, width="stretch"):
                        try:
                            delete_product(delete_product_id_value)
                            st.success("Product delete ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Product delete nahi hua: {exc}")

        if crud_area == "Transaction ledger":
            transaction_action = st.radio("Transaction action", ["Create transaction", "Update transaction", "Delete transaction"], horizontal=True)
            available_product_ids = products["product_id"].astype(str).tolist()
            if transaction_action == "Create transaction":
                if not available_product_ids:
                    st.info("Pehle ek product create karo.")
                else:
                    with st.form("create_transaction_form", clear_on_submit=True):
                        t1, t2 = st.columns(2)
                        with t1:
                            new_transaction_date = st.date_input("Transaction date", value=date.today())
                            new_transaction_product = st.selectbox("Product", available_product_ids, key="create_transaction_product")
                            new_transaction_type = st.selectbox("Type", ["sale", "restock", "return"], key="create_transaction_type")
                        with t2:
                            new_transaction_quantity = st.number_input("Quantity", min_value=1, value=1, step=1)
                            selected_price = products.loc[products["product_id"].astype(str).eq(new_transaction_product), "unit_price"]
                            default_transaction_price = float(selected_price.iloc[0]) if not selected_price.empty else 0.0
                            new_transaction_price = st.number_input("Unit price", min_value=0.0, value=default_transaction_price, step=100.0)
                        create_transaction_submit = st.form_submit_button("Create transaction", width="stretch")
                    if create_transaction_submit:
                        try:
                            create_transaction(new_transaction_date, new_transaction_product, new_transaction_type, new_transaction_quantity, new_transaction_price)
                            st.success("Transaction create ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Transaction create nahi hua: {exc}")

            if transaction_action == "Update transaction":
                if "transaction_id" not in transactions.columns or transactions.empty:
                    st.info("MySQL transactions load hone ke baad yahan update options dikhenge.")
                else:
                    transaction_ids = transactions["transaction_id"].dropna().astype(int).tolist()
                    selected_transaction_id = st.selectbox("Select transaction ID", transaction_ids, key="update_transaction_select")
                    selected_transaction = transactions.loc[transactions["transaction_id"].eq(selected_transaction_id)].iloc[0]
                    with st.form("update_transaction_form"):
                        x1, x2 = st.columns(2)
                        with x1:
                            edit_transaction_date = st.date_input("Transaction date", value=pd.Timestamp(selected_transaction["date"]).date())
                            edit_transaction_product = st.selectbox("Product", available_product_ids, index=available_product_ids.index(str(selected_transaction["product_id"])), key="update_transaction_product")
                            edit_transaction_type = st.selectbox("Type", ["sale", "restock", "return"], index=["sale", "restock", "return"].index(str(selected_transaction["type"])), key="update_transaction_type")
                        with x2:
                            edit_transaction_quantity = st.number_input("Quantity", min_value=1, value=int(selected_transaction["quantity"]), step=1)
                            edit_transaction_price = st.number_input("Unit price", min_value=0.0, value=float(selected_transaction["unit_price"]), step=100.0)
                        update_transaction_submit = st.form_submit_button("Save transaction changes", width="stretch")
                    if update_transaction_submit:
                        try:
                            update_transaction(selected_transaction_id, edit_transaction_date, edit_transaction_product, edit_transaction_type, edit_transaction_quantity, edit_transaction_price)
                            st.success("Transaction update ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Transaction update nahi hua: {exc}")

            if transaction_action == "Delete transaction":
                if "transaction_id" not in transactions.columns or transactions.empty:
                    st.info("MySQL transactions load hone ke baad delete options dikhenge.")
                else:
                    delete_transaction_id_value = st.selectbox("Select transaction ID", transactions["transaction_id"].dropna().astype(int).tolist(), key="delete_transaction_select")
                    confirm_transaction_delete = st.checkbox("I understand this action cannot be undone", key="confirm_transaction_delete")
                    if st.button("Delete transaction", type="primary", disabled=not confirm_transaction_delete, width="stretch"):
                        try:
                            delete_transaction(delete_transaction_id_value)
                            st.success("Transaction delete ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Transaction delete nahi hua: {exc}")

    if page == "AI Insights":
        insights(ai_snapshot, lookback)

    render_admin(page, products, mysql_connection, clear_caches)

st.divider()
contextual(page, ai_snapshot, lookback)
st.caption("GODOWN · Inventory management")
