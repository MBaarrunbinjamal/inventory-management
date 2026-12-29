"""Validate CSV batches and import them atomically into inventory."""
import csv
import hashlib
import io
import json
from datetime import date
from decimal import Decimal, InvalidOperation

from inventory_admin import allocated, session

FIELDS = {
    "Products": ("product_id", "product_name", "category", "stock", "reorder_level", "lead_time_days", "unit_price"),
    "Transactions": ("date", "product_id", "type", "quantity", "unit_price"),
}


def whole(value, minimum=0):
    try:
        n = Decimal(value)
        if not n.is_finite() or n != n.to_integral_value() or not minimum <= n <= 2147483647:
            raise ValueError("Invalid whole number.")
        return int(n)
    except InvalidOperation as exc:
        raise ValueError("Invalid whole number.") from exc


def price_value(value):
    try:
        n = Decimal(value)
        if not n.is_finite() or n < 0 or n > Decimal("9999999999.99") or n != n.quantize(Decimal(".01")):
            raise ValueError("Price must be nonnegative with at most two decimal places.")
        return n.quantize(Decimal(".01"))
    except InvalidOperation as exc:
        raise ValueError("Invalid price.") from exc


def validate_csv(raw, kind):
    fields = FIELDS[kind]
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        headers = [h.strip() for h in (reader.fieldnames or [])]
        if len(headers) != len(set(headers)) or not set(fields).issubset(headers):
            raise ValueError("Required columns: " + ", ".join(fields))
        reader.fieldnames = headers
        rows, seen = [], set()
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"Row {line}: too many columns.")
            r = {k: (row.get(k) or "").strip() for k in fields}
            if not any(r.values()):
                continue
            try:
                if any(not v for v in r.values()):
                    raise ValueError("Required value is empty.")
                if len(r["product_id"]) > 20:
                    raise ValueError("Product ID exceeds 20 characters.")
                r["unit_price"] = price_value(r["unit_price"])
                if kind == "Products":
                    if len(r["product_name"]) > 150 or len(r["category"]) > 100:
                        raise ValueError("Product name or category is too long.")
                    key = r["product_id"].casefold()
                    if key in seen:
                        raise ValueError("Duplicate product ID in CSV.")
                    seen.add(key)
                    for field in ("stock", "reorder_level", "lead_time_days"):
                        r[field] = whole(r[field], 1 if field == "lead_time_days" else 0)
                else:
                    r["date"] = date.fromisoformat(r["date"]).isoformat()
                    r["type"] = r["type"].lower()
                    if r["type"] not in ("sale", "restock", "return"):
                        raise ValueError("Type must be sale, restock or return.")
                    r["quantity"] = whole(r["quantity"], 1)
                rows.append(r)
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"Row {line}: {exc}") from exc
            if len(rows) > 10000:
                raise ValueError("Maximum 10,000 rows per batch.")
    except UnicodeDecodeError as exc:
        raise ValueError("Save CSV as UTF-8.") from exc
    if not rows:
        raise ValueError("CSV has no data rows.")
    return rows


def import_batch(connect, kind, rows):
    """Commit a validated batch once; any failed row rolls back the whole batch."""
    from inventory_stock import movement
    fingerprint = hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()
    with session(connect) as cur:
        cur.execute("SELECT batch_hash FROM import_batches WHERE batch_hash=%s", (fingerprint,))
        if cur.fetchone():
            raise ValueError("This batch has already been imported.")
        # The unique key also prevents simultaneous duplicate imports.
        cur.execute("INSERT INTO import_batches (batch_hash, kind, row_count) VALUES (%s,%s,%s)",
                    (fingerprint, kind, len(rows)))
        if kind == "Products":
            for r in rows:
                cur.execute("SELECT product_id FROM products WHERE product_id=%s FOR UPDATE", (r["product_id"],))
                if cur.fetchone():
                    raise ValueError("Product already exists: " + r["product_id"])
                cur.execute("""INSERT INTO products
                    (product_id,product_name,category,stock,reorder_level,lead_time_days,unit_price)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    tuple(r[k] for k in FIELDS["Products"]))
        elif kind == "Transactions":
            for r in rows:
                pid = r["product_id"]
                cur.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (pid,))
                product = cur.fetchone()
                delta = movement(r["type"], r["quantity"])
                if not product or int(product["stock"]) + delta < allocated(cur, pid):
                    raise ValueError("Unknown product or insufficient unallocated stock: " + pid)
                cur.execute("UPDATE products SET stock=stock+%s WHERE product_id=%s", (delta, pid))
                cur.execute("""INSERT INTO transactions
                    (transaction_date,product_id,type,quantity,unit_price) VALUES (%s,%s,%s,%s,%s)""",
                    (r["date"], pid, r["type"], r["quantity"], r["unit_price"]))
        else:
            raise ValueError("Unknown import type.")
    return len(rows)
