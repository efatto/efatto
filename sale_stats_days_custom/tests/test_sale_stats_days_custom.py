# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import timedelta

from odoo import Command, fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleStatsDaysCustom(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Stats customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Stats product", "type": "consu"}
        )
        order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": cls.product.id,
                            "product_uom_qty": 5.0,
                            "price_unit": 10.0,
                        }
                    )
                ],
            }
        )
        order.action_confirm()
        order.write({"date_order": fields.Datetime.now() - timedelta(days=10)})
        order.flush_recordset()
        cls.order = order

    def test_sale_stat_days_window(self):
        self.env.company.sale_stat_days = 365
        self.product.invalidate_recordset(["sales_count"])
        self.assertAlmostEqual(self.product.sales_count, 5.0)
        self.env.company.sale_stat_days = 1
        self.product.invalidate_recordset(["sales_count"])
        self.assertAlmostEqual(self.product.sales_count, 0.0)
        self.env.company.sale_stat_days = 30
        self.product.invalidate_recordset(["sales_count"])
        self.assertAlmostEqual(self.product.sales_count, 5.0)
