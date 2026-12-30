# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase


class TestStockMoveAvailableDateExpected(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {
                "name": "Search product",
                "type": "consu",
                "is_storable": True,
            }
        )

    def test_search_virtual_available_at_date_move(self):
        value = self.product.virtual_available_at_date_move
        products = self.env["product.product"].search(
            [
                ("id", "=", self.product.id),
                ("virtual_available_at_date_move", "=", value),
            ]
        )
        self.assertIn(self.product, products)
        products = self.env["product.product"].search(
            [
                ("id", "=", self.product.id),
                ("virtual_available_at_date_move", "!=", value),
            ]
        )
        self.assertNotIn(self.product, products)
