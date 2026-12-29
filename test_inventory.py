"""Offline tests. SQLite adapter exercises stock changes without touching MySQL."""
import io
import json
import sqlite3
import unittest

from inventory_stock import change_transaction, movement
from ai_module.gemini import generate_recommendations


class Cursor:
    def __init__(self, connection):
        self.cursor = connection.cursor()

    def execute(self, sql, params=()):
        self.cursor.execute(sql.replace(" FOR UPDATE", "").replace("%s", "?"), params)

    def fetchone(self):
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def close(self):
        self.cursor.close()


class Connection:
    def __init__(self, db):
        self.db = db

    def cursor(self, **kwargs):
        return Cursor(self.db)

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        pass


class StockTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("CREATE TABLE products(product_id TEXT PRIMARY KEY, stock INTEGER); CREATE TABLE transactions(transaction_id INTEGER PRIMARY KEY, transaction_date TEXT, product_id TEXT, type TEXT, quantity INTEGER, unit_price REAL); CREATE TABLE warehouse_stock(product_id TEXT, quantity INTEGER); CREATE TABLE purchase_orders(order_id INTEGER PRIMARY KEY, receipt_transaction_id INTEGER); INSERT INTO products VALUES ('A', 10), ('B', 5);")
        self.connect = lambda: Connection(self.db)

    def tearDown(self):
        self.db.close()

    def stock(self, pid="A"):
        return self.db.execute("SELECT stock FROM products WHERE product_id=?", (pid,)).fetchone()[0]

    def test_movement(self):
        self.assertEqual(movement("sale", 3), -3)
        self.assertEqual(movement("return", 3), 3)
        with self.assertRaises(ValueError):
            movement("sale", 0)

    def test_create_sale(self):
        change_transaction(self.connect, "create", date="2026-01-01", product_id="A", kind="sale", quantity=3, price=2)
        self.assertEqual(self.stock(), 7)

    def test_create_restock(self):
        change_transaction(self.connect, "create", date="2026-01-01", product_id="A", kind="restock", quantity=3, price=2)
        self.assertEqual(self.stock(), 13)

    def test_insufficient_stock(self):
        with self.assertRaises(ValueError):
            change_transaction(self.connect, "create", date="2026-01-01", product_id="A", kind="sale", quantity=11, price=2)
        self.assertEqual(self.stock(), 10)

    def test_update_and_delete(self):
        change_transaction(self.connect, "create", date="2026-01-01", product_id="A", kind="sale", quantity=3, price=2)
        change_transaction(self.connect, "update", transaction_id=1, date="2026-01-01", product_id="B", kind="sale", quantity=2, price=2)
        self.assertEqual((self.stock("A"), self.stock("B")), (10, 3))
        change_transaction(self.connect, "delete", transaction_id=1)
        self.assertEqual(self.stock("B"), 5)

    def test_failed_update_rolls_back(self):
        change_transaction(self.connect, "create", date="2026-01-01", product_id="A", kind="sale", quantity=3, price=2)
        with self.assertRaises(ValueError):
            change_transaction(self.connect, "update", transaction_id=1, date="2026-01-01", product_id="B", kind="sale", quantity=99, price=2)
        self.assertEqual((self.stock("A"), self.stock("B")), (7, 5))


class GeminiTests(unittest.TestCase):
    def setUp(self):
        self.data = [{"product_id": "A", "category": "Audio", "stock": 2, "reorder_level": 5, "lead_time_days": 7, "units_sold": 10}]

    def test_missing_key(self):
        with self.assertRaises(ValueError):
            generate_recommendations(self.data, 30, api_key="")

    def test_valid_response(self):
        content = json.dumps({"recommendations": [{"product_id": "A", "suggested_quantity": 8, "reason": "Low stock"}]})
        response = json.dumps({"candidates": [{"content": {"parts": [{"text": content}]}}]}).encode()
        result = generate_recommendations(self.data, 30, api_key="test", open_url=lambda *a, **k: io.BytesIO(response))
        self.assertEqual(result[0]["suggested_quantity"], 8)

    def test_invalid_response(self):
        with self.assertRaises(ValueError):
            generate_recommendations(self.data, 30, api_key="test", open_url=lambda *a, **k: io.BytesIO(b"{}"))


if __name__ == "__main__":
    unittest.main()
