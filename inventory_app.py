import json
import urllib.error
import urllib.request
from datetime import date, timedelta

import numpy as np
import pandas as pd
import streamlit as st

from ai_module.replenishment import enrich_inventory, insight_summary

try:
    import mysql.connector
except ImportError:
    mysql = None


st.set_page_config(page_title="Intelligent Inventory Management", page_icon="📦", layout="wide")

st.markdown(
    """
    <style>
    :root { --ink: #e8f7ff; --muted: #8da8bd; --blue: #1683ff; --cyan: #00e5ff; --mint: #2df5c3; --panel: rgba(8, 20, 35, .72); --line: rgba(115, 211, 255, .16); }
    .stApp { background: radial-gradient(circle at 15% 8%, rgba(0,229,255,.12) 0, transparent 28%), radial-gradient(circle at 85% 65%, rgba(22,131,255,.12) 0, transparent 31%), #03070d; color: var(--ink); }
    [data-testid="stHeader"] { background: rgba(3, 7, 13, .82); }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #050d18 0%, #02050a 100%); border-right: 1px solid rgba(0,229,255,.18); }
    [data-testid="stSidebar"] * { color: #d9f7ff !important; }
    [data-testid="stSidebar"] .stFileUploader section { border-color: rgba(0,229,255,.28); background: rgba(0,229,255,.05); }
    h1, h2, h3, [data-testid="stMetricLabel"] { font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
    h1 { letter-spacing: -1.4px; }
    .stApp:before { content: ''; position: fixed; inset: 0; z-index: 0; pointer-events: none; opacity: .22; background-image: linear-gradient(rgba(0,229,255,.05) 1px, transparent 1px), linear-gradient(90deg, rgba(0,229,255,.05) 1px, transparent 1px); background-size: 42px 42px; mask-image: linear-gradient(to bottom, black, transparent 78%); }
    .block-container { position: relative; z-index: 1; padding-top: 2rem; padding-bottom: 3rem; max-width: 1450px; }
    .aurora-bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; opacity: .55; }
    .aurora-orb { position: absolute; width: 42vw; height: 42vw; min-width: 320px; min-height: 320px; border-radius: 50%; filter: blur(70px); mix-blend-mode: screen; will-change: transform; }
    .aurora-one { left: -12vw; top: -10vw; background: rgba(0, 229, 255, .20); animation: auroraMoveOne 17s ease-in-out infinite alternate; }
    .aurora-two { right: -14vw; top: 16vh; background: rgba(22, 131, 255, .22); animation: auroraMoveTwo 21s ease-in-out infinite alternate; }
    .aurora-three { left: 30vw; bottom: -23vw; background: rgba(45, 245, 195, .10); animation: auroraMoveThree 25s ease-in-out infinite alternate; }
    .aurora-sheen { position: absolute; inset: -30%; background: linear-gradient(115deg, transparent 38%, rgba(0,229,255,.05) 48%, rgba(22,131,255,.10) 52%, transparent 62%); transform: rotate(-18deg); animation: sheenMove 14s ease-in-out infinite; }
    .hero { position: relative; overflow: hidden; padding: 2.35rem 2.5rem; border-radius: 28px 28px 28px 9px; color: white; background: linear-gradient(120deg, rgba(4,18,34,.96), rgba(0,61,92,.92) 48%, rgba(5,15,32,.96)); border: 1px solid rgba(0,229,255,.32); box-shadow: 0 24px 70px rgba(0,0,0,.32), 0 0 45px rgba(0,229,255,.08), inset 0 0 35px rgba(0,229,255,.04); backdrop-filter: blur(18px); animation: heroIn .7s cubic-bezier(.2,.8,.2,1) both; }
    .hero:before { content: ''; position: absolute; width: 240px; height: 240px; right: 12%; bottom: -185px; border: 1px solid rgba(0,229,255,.18); border-radius: 42px; transform: rotate(28deg) skew(-8deg); box-shadow: 0 0 0 22px rgba(0,229,255,.025), 0 0 0 45px rgba(22,131,255,.025); }
    .hero:after { content: ''; position: absolute; width: 260px; height: 260px; right: -65px; top: -75px; border: 1px solid rgba(0,229,255,.3); border-radius: 50%; box-shadow: 0 0 0 28px rgba(0,229,255,.05), 0 0 0 58px rgba(22,131,255,.04); animation: floatOrb 7s ease-in-out infinite; }
    .hero-kicker { margin: 0 0 .4rem; color: #00e5ff; font: 600 .78rem Inter, ui-sans-serif, system-ui, sans-serif; letter-spacing: 2px; text-transform: uppercase; }
    .hero h1 { display: flex; align-items: center; gap: .75rem; margin: 0; color: white; font-size: clamp(1.8rem, 4vw, 3rem); }
    .brand-mark { display: inline-grid; place-items: center; width: 2.65rem; height: 2.65rem; border: 1px solid rgba(0,229,255,.55); border-radius: 14px 14px 14px 5px; background: rgba(0,229,255,.10); box-shadow: 0 0 24px rgba(0,229,255,.18); }
    .brand-mark svg { width: 1.5rem; height: 1.5rem; stroke: #00e5ff; }
    .hero p { max-width: 650px; margin: .65rem 0 0; color: #bdefff; font-size: 1rem; line-height: 1.65; }
    .hero-meta { display: flex; gap: .55rem; flex-wrap: wrap; margin-top: 1.25rem; }
    .hero-chip { display: inline-flex; align-items: center; gap: .42rem; padding: .38rem .72rem; border: 1px solid rgba(0,229,255,.25); border-radius: 99px; background: rgba(0,229,255,.07); color: #c9f8ff; font-size: .76rem; font-weight: 600; letter-spacing: .3px; backdrop-filter: blur(8px); }
    .hero-chip.live:before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--mint); box-shadow: 0 0 12px var(--mint); animation: livePulse 1.7s ease-in-out infinite; }
    [data-testid="stMetric"] { position: relative; overflow: hidden; padding: 1.1rem 1.2rem; border: 1px solid rgba(0,229,255,.18); border-radius: 19px 19px 19px 6px; background: var(--panel); box-shadow: 0 12px 34px rgba(0,0,0,.25), inset 0 0 20px rgba(0,229,255,.025); backdrop-filter: blur(18px); transition: transform .24s ease, border-color .24s ease, box-shadow .24s ease; animation: riseIn .55s ease-out both; }
    [data-testid="stMetric"]:after { content: ''; position: absolute; width: 110px; height: 5px; top: 0; left: 18px; border-radius: 0 0 12px 12px; background: linear-gradient(90deg, var(--cyan), transparent); opacity: .75; }
    [data-testid="stMetric"]:hover { transform: translateY(-4px); box-shadow: 0 15px 30px rgba(0,229,255,.16); }
    [data-testid="stMetricValue"] { color: #e8f7ff; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
    .section-note { color: var(--muted); margin-top: -.5rem; font-size: .9rem; letter-spacing: .1px; }
    .status-pill { display: inline-block; padding: .25rem .6rem; border-radius: 99px; font-size: .76rem; font-weight: 700; }
    .status-critical { color: #991b1b; background: #fee2e2; }
    .status-reorder { color: #92400e; background: #fef3c7; }
    .status-healthy { color: #065f46; background: #d1fae5; }
    [data-testid="stTabs"] { margin-top: 1.45rem; }
    [data-testid="stTabs"] [data-baseweb="tab-list"] { gap: .45rem; padding: .35rem; border: 1px solid var(--line); border-radius: 15px; background: rgba(6,17,29,.56); backdrop-filter: blur(16px); }
    [data-testid="stTabs"] [data-baseweb="tab"] { height: 2.45rem; padding: 0 1rem; border-radius: 10px; color: #89aabd; font-weight: 600; transition: color .2s ease, background .2s ease, transform .2s ease; }
    [data-testid="stTabs"] [data-baseweb="tab"]:hover { color: #d9f7ff; background: rgba(0,229,255,.07); transform: translateY(-1px); }
    [data-testid="stTabs"] [aria-selected="true"] { color: #001a24 !important; background: linear-gradient(135deg, #00e5ff, #1683ff) !important; box-shadow: 0 7px 20px rgba(0,229,255,.18); }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none; }
    [data-testid="stTextInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] > div, [data-testid="stMultiSelect"] div[data-baseweb="select"] > div { border-color: var(--line); background: rgba(5,14,25,.7); color: var(--ink); border-radius: 11px; }
    [data-testid="stExpander"] { border-color: var(--line); border-radius: 15px; background: rgba(7,18,31,.48); }
    button { min-height: 44px; border-radius: 11px !important; transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease !important; }
    button:hover { transform: translateY(-1px); }
    button:focus-visible, input:focus-visible, [role="combobox"]:focus-visible { outline: 3px solid rgba(0,229,255,.55) !important; outline-offset: 2px; }
    [data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid rgba(0,229,255,.16); }
    div[data-testid="stDownloadButton"] button { border-radius: 10px; border: 1px solid rgba(0,229,255,.45); color: #bff8ff; background: rgba(0,116,150,.24); }
    @keyframes heroIn { from { opacity: 0; transform: translateY(-14px); } to { opacity: 1; transform: translateY(0); } }
    @keyframes riseIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
    @keyframes floatOrb { 0%,100% { transform: translate(0,0) rotate(0); } 50% { transform: translate(-20px,18px) rotate(18deg); } }
    @keyframes auroraMoveOne { from { transform: translate3d(-3vw, 0, 0) scale(1); } to { transform: translate3d(25vw, 16vh, 0) scale(1.18); } }
    @keyframes auroraMoveTwo { from { transform: translate3d(5vw, -8vh, 0) scale(1.08); } to { transform: translate3d(-20vw, 18vh, 0) scale(.86); } }
    @keyframes auroraMoveThree { from { transform: translate3d(-18vw, 5vh, 0) scale(.9); } to { transform: translate3d(20vw, -15vh, 0) scale(1.2); } }
    @keyframes sheenMove { 0%,100% { transform: translate3d(-12%, -8%, 0) rotate(-18deg); opacity: .35; } 50% { transform: translate3d(12%, 8%, 0) rotate(-18deg); opacity: .8; } }
    @keyframes livePulse { 0%,100% { opacity: .65; transform: scale(.85); } 50% { opacity: 1; transform: scale(1.15); } }
    @media (max-width: 800px) { .aurora-orb { filter: blur(48px); opacity: .75; } .hero { padding: 1.5rem; } }
    @media (prefers-reduced-motion: reduce) { *, *:before, *:after { animation: none !important; transition: none !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)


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
    """Read WAMP/MySQL settings from .streamlit/secrets.toml without hard failing."""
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
            """
        )
        if seed:
            cursor.execute("SELECT COUNT(*) FROM products")
            if cursor.fetchone()[0] == 0:
                cursor.executemany(
                    "INSERT INTO products (product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    list(products_seed.itertuples(index=False, name=None)),
                )
            cursor.execute("SELECT COUNT(*) FROM transactions")
            if cursor.fetchone()[0] == 0:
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


@st.cache_data(ttl=15, max_entries=1, show_spinner=False)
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
        return products, transactions
    finally:
        cursor.close()
        conn.close()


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
    execute_mysql(
        "UPDATE products SET product_name=%s, category=%s, stock=%s, reorder_level=%s, lead_time_days=%s, unit_price=%s WHERE product_id=%s",
        (product_name.strip(), category.strip(), int(stock), int(reorder_level), int(lead_time_days), float(unit_price), product_id),
    )


def delete_product(product_id):
    execute_mysql("DELETE FROM products WHERE product_id=%s", (product_id,))


def create_transaction(transaction_date, product_id, transaction_type, quantity, unit_price):
    execute_mysql(
        "INSERT INTO transactions (transaction_date, product_id, type, quantity, unit_price) VALUES (%s,%s,%s,%s,%s)",
        (transaction_date, product_id, transaction_type, int(quantity), float(unit_price)),
    )


def update_transaction(transaction_id, transaction_date, product_id, transaction_type, quantity, unit_price):
    execute_mysql(
        "UPDATE transactions SET transaction_date=%s, product_id=%s, type=%s, quantity=%s, unit_price=%s WHERE transaction_id=%s",
        (transaction_date, product_id, transaction_type, int(quantity), float(unit_price), int(transaction_id)),
    )


def delete_transaction(transaction_id):
    execute_mysql("DELETE FROM transactions WHERE transaction_id=%s", (int(transaction_id),))


def build_metrics(products, transactions, days):
    return enrich_inventory(products, transactions, days)


def money(value):
    return f"₹{value:,.0f}"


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
                "suggestedOrder": int(row.suggested_order),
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


st.markdown(
    """
    <div class="aurora-bg" aria-hidden="true">
      <div class="aurora-orb aurora-one"></div>
      <div class="aurora-orb aurora-two"></div>
      <div class="aurora-orb aurora-three"></div>
      <div class="aurora-sheen"></div>
    </div>
    """,
    unsafe_allow_html=True,
)

products, transactions = sample_data()
st.markdown(
    """
    <section class="hero">
      <div class="hero-kicker">Operations command centre</div>
      <h1><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m3.5 7.8 8.5-4 8.5 4-8.5 4-8.5-4Z"/><path d="M3.5 7.8v8.4l8.5 4 8.5-4V7.8M12 11.8v8.4"/><path d="m7.5 5.9 8.6 4"/></svg></span>Intelligent Inventory</h1>
      <p>Stock visibility, low-stock alerts, sales analysis aur data-driven replenishment suggestions — all in one place.</p>
      <div class="hero-meta">
        <span class="hero-chip live">System live</span>
        <span class="hero-chip">90-day intelligence</span>
        <span class="hero-chip">AI-ready replenishment</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)
st.markdown('<p class="section-note">Live snapshot • Monitor movement, identify risk and plan the next purchase order.</p>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### INVENTORY OS")
    st.caption("Decision-ready stock intelligence")
    st.divider()
    st.header("Controls")
    lookback = st.selectbox("Sales analysis period", [30, 60, 90], index=2, format_func=lambda x: f"Last {x} days")
    st.divider()
    st.subheader("Data source")
    use_mysql = st.toggle("Use MySQL (WAMP)", value=False, help="MySQL mode ke liye .streamlit/secrets.toml configure karo.")
    if use_mysql:
        if mysql_config() is None:
            st.warning("MySQL credentials missing. secrets.toml configure karo.")
        else:
            try:
                db_products, db_transactions = load_mysql_data()
                if db_products.empty or db_transactions.empty:
                    st.warning("MySQL connected, lekin tables empty hain.")
                    if st.button("Create tables + seed demo data", width="stretch"):
                        initialize_mysql_schema(seed=True)
                        st.success("Tables ready and demo data imported.")
                        st.rerun()
                else:
                    products, transactions = db_products, db_transactions
                    st.success("MySQL connected • live data loaded")
            except Exception as exc:
                st.error(f"MySQL connection failed: {exc}")
                st.caption("phpMyAdmin mein inventory_db create karke phir retry karo.")
                if st.button("Initialize MySQL tables", width="stretch"):
                    initialize_mysql_schema(seed=True)
                    st.success("Tables ready and demo data imported.")
                    st.rerun()
    else:
        st.caption("Using local demo data")
    st.divider()
    st.subheader("Notifications")
    notification_recipient = st.text_input("Alert recipient email", placeholder="you@example.com", help="Email report bhejne se pehle address explicitly enter karo.")
    st.caption("Mailer service: http://localhost:3001")
    st.divider()
    st.subheader("Optional CSV upload")
    product_file = st.file_uploader("Products CSV", type="csv", help="Columns: product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price")
    transaction_file = st.file_uploader("Transactions CSV", type="csv", help="Columns: date, product_id, type, quantity, unit_price")
    loaded_products = load_csv(product_file, products.columns.tolist())
    loaded_transactions = load_csv(transaction_file, transactions.columns.tolist())
    if loaded_products is not None and loaded_transactions is not None:
        products, transactions = loaded_products, loaded_transactions
        transactions["date"] = pd.to_datetime(transactions["date"], errors="coerce")
        st.success("Uploaded data loaded")

products, recent, sales = build_metrics(products, transactions, lookback)

total_value = products["inventory_value"].sum()
sales_value = (sales["quantity"] * sales["unit_price"]).sum()
critical = int((products["status"] == "Critical").sum())
reorder = int((products["status"] != "Healthy").sum())

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Inventory value", money(total_value))
k2.metric("Units in stock", f"{products.stock.sum():,.0f}")
k3.metric("Sales value", money(sales_value))
k4.metric("Low-stock SKUs", reorder, f"{critical} critical")
k5.metric("Units sold", f"{sales.quantity.sum():,.0f}")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Overview", "Inventory & Alerts", "Sales Analysis", "Transactions", "Manage Data", "AI Insights"])

with tab1:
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
    st.subheader("Replenishment recommendations")
    rec = products[products["suggested_order"] > 0][["product_name", "status", "stock", "reorder_point", "daily_demand", "suggested_order"]].sort_values("suggested_order", ascending=False)
    if rec.empty:
        st.success("All products are sufficiently stocked.")
    else:
        st.dataframe(rec, width="stretch", hide_index=True, column_config={"daily_demand": st.column_config.NumberColumn("Avg daily demand", format="%.1f"), "reorder_point": st.column_config.NumberColumn("Reorder point", format="%.0f"), "suggested_order": st.column_config.NumberColumn("Suggested order", format="%d")})

with tab2:
    st.subheader("Inventory table")
    st.markdown('<p class="section-note">Use the status filter to focus on urgent replenishment decisions.</p>', unsafe_allow_html=True)
    status_filter = st.multiselect("Filter status", ["Critical", "Reorder Soon", "Healthy"], default=["Critical", "Reorder Soon", "Healthy"])
    view = products[products["status"].isin(status_filter)].copy()
    st.dataframe(view[["product_id", "product_name", "category", "stock", "reorder_level", "reorder_point", "status", "suggested_order", "inventory_value"]], width="stretch", hide_index=True, column_config={"inventory_value": st.column_config.NumberColumn("Inventory value", format="₹%.0f"), "reorder_point": st.column_config.NumberColumn("Reorder point", format="%.0f")})
    st.download_button("Download inventory report", view.to_csv(index=False).encode("utf-8"), "inventory_report.csv", "text/csv")

with tab3:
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

with tab4:
    st.subheader("Stock transactions")
    st.markdown('<p class="section-note">The full movement ledger behind the dashboard metrics.</p>', unsafe_allow_html=True)
    transaction_view = transactions.sort_values("date", ascending=False).copy()
    st.dataframe(transaction_view, width="stretch", hide_index=True)
    st.download_button("Download transactions", transaction_view.to_csv(index=False).encode("utf-8"), "transactions.csv", "text/csv")

with tab5:
    st.markdown("### CRUD workspace")
    st.markdown('<p class="section-note">Manage products and stock transactions directly in your MySQL database.</p>', unsafe_allow_html=True)
    if not use_mysql:
        st.info("CRUD ke liye sidebar mein **Use MySQL (WAMP)** enable karo. Local demo data read-only mode mein hai.")
    else:
        product_crud, transaction_crud = st.tabs(["Product catalog", "Transaction ledger"])
        with product_crud:
            create_product_tab, update_product_tab, delete_product_tab = st.tabs(["Create product", "Update product", "Delete product"])
            with create_product_tab:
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

            with update_product_tab:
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

            with delete_product_tab:
                if product_ids:
                    delete_product_id_value = st.selectbox("Select product to delete", product_ids, key="delete_product_select")
                    st.warning("Product delete karne se pehle uske transactions delete karne pad sakte hain.")
                    confirm_product_delete = st.checkbox("I understand this action cannot be undone", key="confirm_product_delete")
                    if st.button("Delete product", type="primary", disabled=not confirm_product_delete, width="stretch"):
                        try:
                            delete_product(delete_product_id_value)
                            st.success("Product delete ho gaya.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Product delete nahi hua: {exc}")

        with transaction_crud:
            create_transaction_tab, update_transaction_tab, delete_transaction_tab = st.tabs(["Create transaction", "Update transaction", "Delete transaction"])
            available_product_ids = products["product_id"].astype(str).tolist()
            with create_transaction_tab:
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

            with update_transaction_tab:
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

            with delete_transaction_tab:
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

with tab6:
    st.markdown("### Explainable replenishment intelligence")
    st.markdown('<p class="section-note">Recommendations are calculated from recent sales velocity, reorder levels, lead time and a 25% safety buffer.</p>', unsafe_allow_html=True)
    insight_left, insight_right = st.columns([1, 1.5])
    with insight_left:
        st.markdown("#### Decision summary")
        for insight in insight_summary(products):
            st.markdown(f"- {insight}")
        st.caption("This is an explainable recommendation engine, not an autonomous purchasing decision. Verify supplier availability before ordering.")
    with insight_right:
        st.markdown("#### Risk-ranked SKUs")
        risk_view = products.sort_values(["risk_score", "units_sold"], ascending=[False, False])[["product_name", "status", "risk_score", "stock_cover_days", "daily_demand", "suggested_order", "recommendation"]]
        st.dataframe(
            risk_view,
            width="stretch",
            hide_index=True,
            column_config={
                "risk_score": st.column_config.ProgressColumn("Risk score", min_value=0, max_value=100, format="%.1f"),
                "stock_cover_days": st.column_config.NumberColumn("Stock cover (days)", format="%.1f"),
                "daily_demand": st.column_config.NumberColumn("Daily demand", format="%.1f"),
                "suggested_order": st.column_config.NumberColumn("Suggested order", format="%d"),
            },
        )

st.divider()
st.caption("Replenishment logic: reorder point = average daily demand × lead time + reorder level; suggested order includes a 25% buffer.")
