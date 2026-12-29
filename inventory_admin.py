"""Persistent supplier, warehouse, purchase order and settings operations."""
from contextlib import contextmanager
from decimal import Decimal


@contextmanager
def session(connect):
    conn = connect()
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS import_batches (
        batch_hash CHAR(64) PRIMARY KEY, kind VARCHAR(20) NOT NULL,
        row_count INT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL, contact VARCHAR(200) NOT NULL DEFAULT ''
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS warehouses (
        warehouse_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL, capacity INT NOT NULL
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS warehouse_stock (
        warehouse_id INT NOT NULL, product_id VARCHAR(20) NOT NULL, quantity INT NOT NULL,
        PRIMARY KEY (warehouse_id, product_id),
        FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS purchase_orders (
        order_id INT AUTO_INCREMENT PRIMARY KEY, supplier_id INT NOT NULL,
        warehouse_id INT NOT NULL, product_id VARCHAR(20) NOT NULL,
        quantity INT NOT NULL, unit_price DECIMAL(12,2) NOT NULL,
        status ENUM('draft','ordered','received','cancelled') NOT NULL DEFAULT 'draft',
        receipt_transaction_id INT NULL UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
        FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id),
        FOREIGN KEY (receipt_transaction_id) REFERENCES transactions(transaction_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS app_settings (
        setting_key VARCHAR(80) PRIMARY KEY, setting_value VARCHAR(255) NOT NULL
    ) ENGINE=InnoDB""",
)


def initialize(connect):
    with session(connect) as cur:
        from inventory_schema import product_charset
        charset = product_charset(cur)
        for statement in SCHEMA:
            cur.execute(statement + charset)


def records(connect, names=None):
    allowed = ("suppliers", "warehouses", "warehouse_stock", "purchase_orders", "app_settings")
    names = allowed if names is None else names
    if any(name not in allowed for name in names):
        raise ValueError("Unknown record type.")
    with session(connect) as cur:
        result = {}
        for name in names:
            cur.execute("SELECT * FROM " + name)
            result[name] = cur.fetchall()
        return result


def settings(connect):
    with session(connect) as cur:
        cur.execute("SELECT setting_key, setting_value FROM app_settings")
        return {r["setting_key"]: r["setting_value"] for r in cur.fetchall()}


def save_supplier(connect, name, contact, supplier_id=None):
    name, contact = name.strip(), contact.strip()
    if not name or len(name) > 150 or len(contact) > 200:
        raise ValueError("Enter a valid supplier name and contact.")
    with session(connect) as cur:
        if supplier_id is None:
            cur.execute("INSERT INTO suppliers (name, contact) VALUES (%s,%s)", (name, contact))
        else:
            cur.execute("UPDATE suppliers SET name=%s, contact=%s WHERE supplier_id=%s", (name, contact, supplier_id))
            if cur.rowcount == 0:
                cur.execute("SELECT supplier_id FROM suppliers WHERE supplier_id=%s", (supplier_id,))
                if not cur.fetchone():
                    raise ValueError("Supplier not found.")


def save_warehouse(connect, name, capacity, warehouse_id=None):
    name = name.strip()
    if not name or len(name) > 150 or int(capacity) != capacity or capacity < 1:
        raise ValueError("Enter a name and positive whole capacity.")
    with session(connect) as cur:
        if warehouse_id is None:
            cur.execute("INSERT INTO warehouses (name, capacity) VALUES (%s,%s)", (name, int(capacity)))
        else:
            cur.execute("SELECT warehouse_id FROM warehouses WHERE warehouse_id=%s FOR UPDATE", (warehouse_id,))
            if not cur.fetchone():
                raise ValueError("Warehouse not found.")
            cur.execute("SELECT COALESCE(SUM(quantity),0) AS used FROM warehouse_stock WHERE warehouse_id=%s", (warehouse_id,))
            if cur.fetchone()["used"] > capacity:
                raise ValueError("Capacity cannot be below allocated stock.")
            cur.execute("UPDATE warehouses SET name=%s, capacity=%s WHERE warehouse_id=%s", (name, int(capacity), warehouse_id))


def allocated(cur, product_id):
    cur.execute("SELECT COALESCE(SUM(quantity),0) AS total FROM warehouse_stock WHERE product_id=%s", (product_id,))
    return int(cur.fetchone()["total"])


def allocate(connect, product_id, warehouse_id, delta):
    if isinstance(delta, bool) or int(delta) != delta or delta == 0:
        raise ValueError("Enter a nonzero whole quantity.")
    with session(connect) as cur:
        cur.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (product_id,))
        product = cur.fetchone()
        if not product:
            raise ValueError("Product not found.")
        cur.execute("SELECT capacity FROM warehouses WHERE warehouse_id=%s FOR UPDATE", (warehouse_id,))
        warehouse = cur.fetchone()
        if not warehouse:
            raise ValueError("Warehouse not found.")
        cur.execute("SELECT quantity FROM warehouse_stock WHERE warehouse_id=%s AND product_id=%s", (warehouse_id, product_id))
        row = cur.fetchone()
        new_quantity = (int(row["quantity"]) if row else 0) + int(delta)
        cur.execute("SELECT COALESCE(SUM(quantity),0) AS total FROM warehouse_stock WHERE warehouse_id=%s", (warehouse_id,))
        used = int(cur.fetchone()["total"])
        if new_quantity < 0 or used + delta > warehouse["capacity"] or allocated(cur, product_id) + delta > product["stock"]:
            raise ValueError("Insufficient unallocated stock, warehouse capacity or allocated quantity.")
        if new_quantity == 0:
            cur.execute("DELETE FROM warehouse_stock WHERE warehouse_id=%s AND product_id=%s", (warehouse_id, product_id))
        else:
            cur.execute("""INSERT INTO warehouse_stock (warehouse_id,product_id,quantity) VALUES (%s,%s,%s)
                ON DUPLICATE KEY UPDATE quantity=VALUES(quantity)""", (warehouse_id, product_id, new_quantity))


def create_order(connect, supplier_id, warehouse_id, product_id, quantity, price):
    if int(quantity) != quantity or quantity < 1 or Decimal(str(price)) < 0:
        raise ValueError("Positive quantity and nonnegative price required.")
    with session(connect) as cur:
        cur.execute("""INSERT INTO purchase_orders (supplier_id,warehouse_id,product_id,quantity,unit_price)
            VALUES (%s,%s,%s,%s,%s)""", (supplier_id, warehouse_id, product_id, int(quantity), price))


def edit_order(connect, order_id, supplier_id, warehouse_id, product_id, quantity, price):
    if int(quantity) != quantity or quantity < 1 or Decimal(str(price)) < 0:
        raise ValueError("Positive quantity and nonnegative price required.")
    with session(connect) as cur:
        cur.execute("SELECT status FROM purchase_orders WHERE order_id=%s FOR UPDATE", (order_id,))
        row = cur.fetchone()
        if not row or row["status"] != "draft":
            raise ValueError("Only draft orders can be edited.")
        cur.execute("""UPDATE purchase_orders SET supplier_id=%s,warehouse_id=%s,product_id=%s,
            quantity=%s,unit_price=%s WHERE order_id=%s""",
            (supplier_id, warehouse_id, product_id, int(quantity), price, order_id))


def order_action(connect, order_id, action):
    with session(connect) as cur:
        cur.execute("SELECT * FROM purchase_orders WHERE order_id=%s FOR UPDATE", (order_id,))
        order = cur.fetchone()
        if not order:
            raise ValueError("Order not found.")
        status = order["status"]
        if action == "order" and status == "draft":
            new_status = "ordered"
        elif action == "cancel" and status in ("draft", "ordered"):
            new_status = "cancelled"
        elif action == "receive" and status == "ordered":
            pid, wid, qty = order["product_id"], order["warehouse_id"], int(order["quantity"])
            cur.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (pid,))
            if not cur.fetchone():
                raise ValueError("Product not found.")
            cur.execute("SELECT capacity FROM warehouses WHERE warehouse_id=%s FOR UPDATE", (wid,))
            capacity = cur.fetchone()["capacity"]
            cur.execute("SELECT COALESCE(SUM(quantity),0) AS total FROM warehouse_stock WHERE warehouse_id=%s", (wid,))
            if int(cur.fetchone()["total"]) + qty > capacity:
                raise ValueError("Warehouse capacity exceeded.")
            cur.execute("UPDATE products SET stock=stock+%s WHERE product_id=%s", (qty, pid))
            cur.execute("""INSERT INTO warehouse_stock (warehouse_id,product_id,quantity) VALUES (%s,%s,%s)
                ON DUPLICATE KEY UPDATE quantity=quantity+VALUES(quantity)""", (wid, pid, qty))
            cur.execute("""INSERT INTO transactions (transaction_date,product_id,type,quantity,unit_price)
                VALUES (CURRENT_DATE,%s,'restock',%s,%s)""", (pid, qty, order["unit_price"]))
            cur.execute("UPDATE purchase_orders SET receipt_transaction_id=%s WHERE order_id=%s", (cur.lastrowid, order_id))
            new_status = "received"
        else:
            raise ValueError("This action is not available for the current order status.")
        cur.execute("UPDATE purchase_orders SET status=%s WHERE order_id=%s", (new_status, order_id))


def save_settings(connect, currency, sound):
    if currency not in ("PKR", "USD", "INR"):
        raise ValueError("Unsupported currency.")
    with session(connect) as cur:
        for key, value in (("currency", currency), ("sound", "1" if sound else "0")):
            cur.execute("""INSERT INTO app_settings (setting_key,setting_value) VALUES (%s,%s)
                ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)""", (key, value))


def delete_entity(connect, entity, record_id):
    targets = {"supplier": ("suppliers", "supplier_id"), "warehouse": ("warehouses", "warehouse_id")}
    if entity not in targets:
        raise ValueError("Unknown record type.")
    table, key = targets[entity]
    with session(connect) as cur:
        cur.execute(f"DELETE FROM {table} WHERE {key}=%s", (record_id,))
        if cur.rowcount != 1:
            raise ValueError("Record not found.")


def edit_product(connect, product_id, name, category, stock, reorder, lead, price):
    if not name.strip() or not category.strip() or stock < 0 or reorder < 0 or lead < 1 or price < 0:
        raise ValueError("Invalid product fields.")
    with session(connect) as cur:
        cur.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (product_id,))
        if not cur.fetchone() or allocated(cur, product_id) > stock:
            raise ValueError("Product missing or stock below allocated quantity.")
        cur.execute("""UPDATE products SET product_name=%s,category=%s,stock=%s,reorder_level=%s,
            lead_time_days=%s,unit_price=%s WHERE product_id=%s""",
            (name.strip(), category.strip(), stock, reorder, lead, price, product_id))

def delete_product(connect, product_id):
    """Delete only products without dependent inventory records."""
    with session(connect) as cur:
        cur.execute("SELECT product_id FROM products WHERE product_id=%s FOR UPDATE", (product_id,))
        if not cur.fetchone():
            raise ValueError("Product not found.")
        references = []
        for table, label in (("transactions", "transactions"), ("purchase_orders", "purchase orders"),
                             ("warehouse_stock", "warehouse allocations")):
            cur.execute(f"SELECT COUNT(*) AS total FROM {table} WHERE product_id=%s", (product_id,))
            count = int(cur.fetchone()["total"])
            if count:
                references.append(f"{count} {label}")
        if references:
            raise ValueError("Product ki history linked hai (" + ", ".join(references) +
                             "). History preserve karne ke liye delete nahi kiya. Product ko Update tab se edit kar sakte ho.")
        cur.execute("DELETE FROM products WHERE product_id=%s", (product_id,))
