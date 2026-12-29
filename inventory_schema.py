"""Compatibility helpers for existing MySQL inventory tables."""
import re


def product_charset(cursor):
    cursor.execute("""SELECT CHARACTER_SET_NAME, COLLATION_NAME
        FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE()
        AND TABLE_NAME='products' AND COLUMN_NAME='product_id'""")
    row = cursor.fetchone()
    if isinstance(row, dict):
        row = (row["CHARACTER_SET_NAME"], row["COLLATION_NAME"])
    if not row or not all(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_]+", v) for v in row):
        raise RuntimeError("products.product_id ki character settings nahi milin.")
    return f" DEFAULT CHARACTER SET {row[0]} COLLATE {row[1]}"


def prepare_existing_tables(cursor):
    # MyISAM does not enforce foreign keys. Convert parent before child.
    for table in ("products", "transactions"):
        cursor.execute("""SELECT ENGINE FROM information_schema.TABLES
            WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s""", (table,))
        row = cursor.fetchone()
        if row and row[0].upper() == "MYISAM":
            cursor.execute(f"ALTER TABLE `{table}` ENGINE=InnoDB")


def ensure_transaction_relation(cursor):
    cursor.execute("""SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='transactions'
        AND COLUMN_NAME='product_id' AND REFERENCED_TABLE_NAME='products'
        AND REFERENCED_COLUMN_NAME='product_id'""")
    if cursor.fetchone()[0]:
        return
    cursor.execute("""SELECT COUNT(*) FROM transactions t LEFT JOIN products p
        ON p.product_id=t.product_id WHERE p.product_id IS NULL""")
    if cursor.fetchone()[0]:
        raise RuntimeError("Transactions mein missing products ke records hain. Data delete nahi kiya gaya. Pehle un product IDs ko restore karo.")
    cursor.execute("""ALTER TABLE transactions ADD CONSTRAINT fk_transactions_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)""")
