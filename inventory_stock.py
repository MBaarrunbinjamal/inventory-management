"""Atomic stock movements for MySQL inventory transactions."""
from inventory_admin import allocated

EFFECT = {"sale": -1, "restock": 1, "return": 1}


def movement(kind, quantity):
    if kind not in EFFECT or isinstance(quantity, bool) or int(quantity) != quantity or quantity <= 0:
        raise ValueError("Transaction type and positive whole quantity required.")
    return EFFECT[kind] * int(quantity)


def change_transaction(connect, action, *, transaction_id=None, date=None, product_id=None, kind=None, quantity=None, price=None):
    """Reverse the old movement and apply the new one in one database transaction."""
    if action not in {"create", "update", "delete"}:
        raise ValueError("Unknown action")
    new_delta = movement(kind, quantity) if action != "delete" else 0
    if action != "delete" and (not product_id or date is None or price is None or price < 0):
        raise ValueError("Product, date and non-negative price required.")
    conn = connect()
    cursor = conn.cursor(dictionary=True)
    try:
        changes = {}
        if action != "create":
            cursor.execute("SELECT product_id, type, quantity FROM transactions WHERE transaction_id=%s FOR UPDATE", (transaction_id,))
            old = cursor.fetchone()
            if not old:
                raise ValueError("Transaction not found.")
            cursor.execute("SELECT order_id FROM purchase_orders WHERE receipt_transaction_id=%s", (transaction_id,))
            if cursor.fetchone():
                raise ValueError("Purchase order receipts cannot be edited or deleted.")
            changes[old["product_id"]] = -movement(old["type"], old["quantity"])
        if action != "delete":
            changes[product_id] = changes.get(product_id, 0) + new_delta
        # Lock products in a stable order when an edit moves between products.
        for pid in sorted(changes):
            cursor.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (pid,))
            row = cursor.fetchone()
            if row is None or int(row["stock"]) + changes[pid] < allocated(cursor, pid):
                raise ValueError("Product missing or insufficient unallocated stock. Release warehouse allocations first.")
            cursor.execute("UPDATE products SET stock=stock+%s WHERE product_id=%s", (changes[pid], pid))
        if action == "create":
            cursor.execute("INSERT INTO transactions (transaction_date, product_id, type, quantity, unit_price) VALUES (%s,%s,%s,%s,%s)", (date, product_id, kind, int(quantity), price))
        elif action == "update":
            cursor.execute("UPDATE transactions SET transaction_date=%s, product_id=%s, type=%s, quantity=%s, unit_price=%s WHERE transaction_id=%s", (date, product_id, kind, int(quantity), price, transaction_id))
        else:
            cursor.execute("DELETE FROM transactions WHERE transaction_id=%s", (transaction_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
