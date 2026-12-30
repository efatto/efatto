# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from datetime import timedelta

from odoo import Command, fields
from odoo.tests import TransactionCase


class TestProcurementDays(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.procurement_days = 30
        cls.company.po_lead = 0
        cls.company.days_to_purchase = 0
        cls.vendor = cls.env["res.partner"].create({"name": "Procurement vendor"})
        cls.stock_location = cls.env.ref("stock.stock_location_stock")
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.orderpoint, cls.move = cls._create_product_orderpoint(
            "Future demand product", delay=0, move_days=20
        )
        cls.orderpoint_lead, cls.move_lead = cls._create_product_orderpoint(
            "Long lead product", delay=60, move_days=40
        )

    @classmethod
    def _create_product_orderpoint(cls, name, delay, move_days):
        product = cls.env["product.product"].create(
            {
                "name": name,
                "type": "consu",
                "is_storable": True,
                "seller_ids": [
                    Command.create(
                        {
                            "partner_id": cls.vendor.id,
                            "delay": delay,
                            "price": 1.0,
                            "min_qty": 0.0,
                        }
                    )
                ],
            }
        )
        move = cls.env["stock.move"].create(
            {
                "name": name,
                "product_id": product.id,
                "product_uom_qty": 5.0,
                "product_uom": product.uom_id.id,
                "location_id": cls.stock_location.id,
                "location_dest_id": cls.customer_location.id,
                "date": fields.Datetime.now() + timedelta(days=move_days),
            }
        )
        move._action_confirm()
        orderpoint = cls.env["stock.warehouse.orderpoint"].create(
            {
                "product_id": product.id,
                "location_id": cls.stock_location.id,
                "product_min_qty": 0.0,
                "product_max_qty": 0.0,
            }
        )
        return orderpoint, move

    def test_future_demand_in_procurement_horizon(self):
        self.assertEqual(self.orderpoint.lead_days_date, fields.Date.today())
        self.assertLess(self.orderpoint.qty_forecast, 0.0)
        self.assertGreater(self.orderpoint.qty_to_order, 0.0)

    def test_lead_time_longer_than_procurement_days(self):
        self.assertGreater(self.orderpoint_lead.lead_days_date, fields.Date.today())
        self.assertLess(self.orderpoint_lead.qty_forecast, 0.0)
