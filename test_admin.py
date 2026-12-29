"""Offline checks of administration decisions using a simulated cursor."""
import unittest
from unittest.mock import MagicMock
import inventory_admin as admin


class AdminTests(unittest.TestCase):
    def setUp(self):
        self.conn = MagicMock()
        self.cur = self.conn.cursor.return_value
        self.connect = lambda: self.conn

    def test_invalid_supplier(self):
        with self.assertRaises(ValueError):
            admin.save_supplier(self.connect, " ", "")
        self.conn.cursor.assert_not_called()

    def test_allocate_capacity_limit(self):
        self.cur.fetchone.side_effect = [{"stock": 20}, {"capacity": 5}, None, {"total": 4}]
        with self.assertRaises(ValueError):
            admin.allocate(self.connect, "P1", 1, 2)
        self.conn.rollback.assert_called_once()

    def test_receive_requires_ordered_status(self):
        self.cur.fetchone.return_value = {"status": "draft"}
        with self.assertRaises(ValueError):
            admin.order_action(self.connect, 1, "receive")
        self.conn.rollback.assert_called_once()

    def test_receive_updates_ledger_and_stock(self):
        self.cur.fetchone.side_effect = [
            {"status": "ordered", "product_id": "P1", "warehouse_id": 1, "quantity": 3, "unit_price": 20},
            {"stock": 10}, {"capacity": 30}, {"total": 5},
        ]
        self.cur.lastrowid = 42
        admin.order_action(self.connect, 1, "receive")
        queries = [call.args[0] for call in self.cur.execute.call_args_list]
        self.assertTrue(any("INSERT INTO transactions" in q for q in queries))
        self.assertTrue(any("UPDATE products SET stock" in q for q in queries))
        self.conn.commit.assert_called_once()

    def test_settings_validation(self):
        with self.assertRaises(ValueError):
            admin.save_settings(self.connect, "EUR", False)


if __name__ == "__main__":
    unittest.main()
