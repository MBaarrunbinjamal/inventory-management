import unittest
from decimal import Decimal
from inventory_import import validate_csv, price_value, whole

HEADER = b"product_id,product_name,category,stock,reorder_level,lead_time_days,unit_price\n"


class ImportTests(unittest.TestCase):
    def test_clean_product(self):
        rows = validate_csv(HEADER + b" P001 , Mouse , Accessories ,10.0, 3,7,12.50\n", "Products")
        self.assertEqual(rows[0]["product_id"], "P001")
        self.assertEqual(rows[0]["stock"], 10)
        self.assertEqual(rows[0]["unit_price"], Decimal("12.50"))

    def test_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_csv(HEADER + b"P1,A,C,1,1,1,1\np1,B,C,1,1,1,1\n", "Products")

    def test_invalid_numbers(self):
        for value in ("NaN", "-1", "1.5", "Infinity"):
            with self.assertRaises(ValueError):
                whole(value)
        with self.assertRaises(ValueError):
            price_value("1.234")

    def test_transactions(self):
        raw = b"date,product_id,type,quantity,unit_price\n2026-01-01,P1, SALE ,2,15\n"
        rows = validate_csv(raw, "Transactions")
        self.assertEqual(rows[0]["type"], "sale")
        with self.assertRaisesRegex(ValueError, "Row 2"):
            validate_csv(raw.replace(b"SALE", b"unknown"), "Transactions")

    def test_missing_headers(self):
        with self.assertRaises(ValueError):
            validate_csv(b"product_id\nP1\n", "Products")


if __name__ == "__main__":
    unittest.main()

class BatchTransactionTests(unittest.TestCase):
    def test_failure_rolls_back(self):
        from unittest.mock import MagicMock
        from inventory_import import import_batch
        conn = MagicMock()
        cur = conn.cursor.return_value
        cur.fetchone.side_effect = [None, {"stock": 1}]
        # The allocation lookup runs after the product lock.
        cur.fetchone.side_effect = [None, {"stock": 1}, {"total": 0}]
        rows = [{"date": "2026-01-01", "product_id": "P1", "type": "sale",
                 "quantity": 2, "unit_price": Decimal("10.00")}]
        with self.assertRaises(ValueError):
            import_batch(lambda: conn, "Transactions", rows)
        conn.rollback.assert_called_once()
        conn.commit.assert_not_called()

    def test_duplicate_batch_rejected(self):
        from unittest.mock import MagicMock
        from inventory_import import import_batch
        conn = MagicMock()
        conn.cursor.return_value.fetchone.return_value = {"batch_hash": "existing"}
        with self.assertRaisesRegex(ValueError, "already"):
            import_batch(lambda: conn, "Products", [{"product_id": "P1"}])
        conn.rollback.assert_called_once()
