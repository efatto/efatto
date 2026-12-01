# Copyright 2022 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests import Form, TransactionCase


class StockOrderpointGeneratorSale(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.stock_location = cls.warehouse.lot_stock_id
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.buy_route = cls.env.ref("purchase_stock.route_warehouse0_buy")
        cls.vendor = cls.env.ref("base.res_partner_3")
        cls.categ = cls.env["product.category"].create({"name": "Test Category"})
        cls.product = cls._create_product("Product Test", "TEST001", 50.0)
        cls._create_outgoing_move(cls.product, 100)

    @classmethod
    def _create_product(cls, name, code, price, delay=30, **vals):
        supplierinfo = cls.env["product.supplierinfo"].create(
            {"partner_id": cls.vendor.id, "delay": delay}
        )
        product_vals = {
            "name": name,
            "default_code": code,
            "standard_price": price,
            "categ_id": cls.categ.id,
            "seller_ids": [(6, 0, [supplierinfo.id])],
            "route_ids": [(6, 0, [cls.buy_route.id])],
            "orderpoint_generate_active": True,
        }
        product_vals.update(vals)
        return cls.env["product.product"].create(product_vals)

    @classmethod
    def _create_outgoing_move(cls, product, qty):
        move = cls.env["stock.move"].create(
            {
                "name": "Test outgoing move",
                "product_id": product.id,
                "product_uom_qty": qty,
                "product_uom": product.uom_id.id,
                "location_id": cls.stock_location.id,
                "location_dest_id": cls.customer_location.id,
            }
        )
        move._action_confirm()
        move.quantity = qty
        move.picked = True
        move._action_done()
        return move

    def _create_template(self, **vals):
        template_vals = {
            "location_id": self.stock_location.id,
            "is_new_orderpoint_draft": False,
            "compute_on_sale": True,
            "auto_min_qty": True,
            "auto_max_qty": True,
            "auto_min_qty_criteria": "max",
            "auto_max_qty_criteria": "sum",
            "move_days": 365,
            "service_level": 0.95,
            "order_mngt_cost": 50,
            "product_ctg_ids": [(6, 0, [self.categ.id])],
        }
        template_vals.update(vals)
        return self.env["stock.warehouse.orderpoint.template"].create(template_vals)

    def _get_orderpoints(self, template):
        return (
            self.env["stock.warehouse.orderpoint"]
            .with_context(active_test=False)
            .search([("orderpoint_tmpl_id", "=", template.id)])
        )

    def test_00_auto_generate_draft_orderpoints(self):
        """Auto generation creates draft orderpoints and no purchase orders"""
        template = self._create_template(
            auto_generate=True, is_new_orderpoint_draft=True
        )
        self.env["stock.warehouse.orderpoint.template"]._cron_create_auto_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        self.assertTrue(orderpoints.is_draft)
        self.assertFalse(orderpoints.active)
        # run it again: previous draft orderpoints are replaced, not duplicated
        self.env["stock.warehouse.orderpoint.template"]._cron_create_auto_orderpoints()
        self.assertEqual(len(self._get_orderpoints(template)), 1)
        # draft orderpoints are inactive: the scheduler does not reorder them
        self.env["procurement.group"].run_scheduler()
        self.assertFalse(
            self.env["purchase.order"].search(
                [("order_line.orderpoint_id", "in", orderpoints.ids)]
            )
        )

    def test_01_create_instances_basic(self):
        """Test button_create_orderpoints creates orderpoints with correct fields"""
        template = self._create_template(variation_percent=10)
        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        orderpoint = orderpoints
        self.assertEqual(orderpoint.orderpoint_tmpl_id, template)
        self.assertEqual(orderpoint.product_id, self.product)
        self.assertEqual(orderpoint.location_id, self.stock_location)
        self.assertIn(self.product.default_code, orderpoint.name)
        self.assertTrue(orderpoint.active)
        self.assertFalse(orderpoint.is_draft)
        self.assertTrue(orderpoint.product_min_qty >= 0)
        self.assertTrue(orderpoint.product_max_qty >= orderpoint.product_min_qty)

    def test_02_onchange_and_auto_min_max(self):
        """Test compute_on_sale onchange and auto min/max quantities"""
        template = self._create_template(
            compute_on_sale=False,
            auto_min_qty=False,
            auto_max_qty=False,
        )
        template_form = Form(template)
        template_form.compute_on_sale = True
        template = template_form.save()
        self.assertTrue(template.auto_min_qty)
        self.assertTrue(template.auto_max_qty)
        self.assertEqual(template.auto_max_qty_criteria, "sum")

        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        orderpoint = orderpoints
        # min/max are computed from the 100 units sold in the period
        self.assertGreater(orderpoint.product_min_qty, 0)
        self.assertGreater(orderpoint.product_max_qty, orderpoint.product_min_qty)

    def test_03_create_instances_draft_mode(self):
        """Test new orderpoints are draft and inactive when the flag is set"""
        template = self._create_template(is_new_orderpoint_draft=True)
        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        self.assertTrue(orderpoints.is_draft)
        self.assertFalse(orderpoints.active)

    def test_03b_confirm_draft_orderpoints(self):
        """Test draft orderpoints are confirmed and old ones disabled"""
        template = self._create_template(is_new_orderpoint_draft=True)
        template.button_create_orderpoints()
        draft_orderpoints = self._get_orderpoints(template)
        template.button_confirm_orderpoints()
        self.assertFalse(draft_orderpoints.is_draft)
        self.assertTrue(draft_orderpoints.active)
        self.assertEqual(template.orderpoint_count, 1)
        self.assertEqual(template.draft_orderpoint_count, 0)

    def test_04_create_instances_qty_multiple(self):
        """Test qty_multiple is set from the product purchase multiple qty"""
        self.product.purchase_multiple_qty = 5
        template = self._create_template()
        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        self.assertEqual(orderpoints.qty_multiple, 5)

    def test_05_create_instances_variation_percent(self):
        """Test variation_percent increases the computed min quantity"""
        template = self._create_template(variation_percent=0)
        template.button_create_orderpoints()
        min_qty_no_variation = self._get_orderpoints(template).product_min_qty

        template = self._create_template(variation_percent=100)
        template.button_create_orderpoints()
        min_qty_variation = self._get_orderpoints(template).product_min_qty
        self.assertGreater(min_qty_variation, min_qty_no_variation)

    def test_06_create_instances_exclude_phantom_bom(self):
        """Test products with a phantom BOM are excluded"""
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "type": "phantom",
            }
        )
        template = self._create_template()
        template.button_create_orderpoints()
        self.assertFalse(self._get_orderpoints(template))
        self.assertIn("phantom bom", template.log_info.lower())

    def test_07_create_instances_exclude_missing_price(self):
        """Test products without standard price are excluded"""
        product_no_price = self._create_product("Product Without Price", "NOPRICE", 0)
        template = self._create_template()
        template.button_create_orderpoints()
        self.assertFalse(
            self._get_orderpoints(template).filtered(
                lambda o: o.product_id == product_no_price
            )
        )
        self.assertIn("missing price", template.log_info.lower())

    def test_08_create_instances_compute_on_out(self):
        """Test compute_on_out computes quantities from all outgoing moves"""
        template = self._create_template(compute_on_sale=False, compute_on_out=True)
        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 1)
        self.assertEqual(orderpoints.orderpoint_tmpl_id, template)
        self.assertGreater(orderpoints.product_max_qty, 0)

    def test_09_create_instances_log_info(self):
        """Test log_info is populated with the calculation details"""
        template = self._create_template(move_days=180, service_level=0.97)
        template.button_create_orderpoints()
        self.assertTrue(template.log_info)
        self.assertIn(self.product.default_code, template.log_info)
        self.assertIn("Move days", template.log_info)
        self.assertIn("Qty by day", template.log_info)
        self.assertIn("Purchase delay", template.log_info)
        self.assertIn("Security stock", template.log_info)
        self.assertIn("Minimum qty", template.log_info)
        self.assertIn("Maximum qty", template.log_info)

    def test_10_create_instances_multiple_products(self):
        """Test multiple products in the template category get an orderpoint"""
        product2 = self._create_product("Product Test 2", "TEST002", 75.0)
        product3 = self._create_product("Product Test 3", "TEST003", 100.0)
        self._create_outgoing_move(product2, 50)
        self._create_outgoing_move(product3, 25)
        template = self._create_template()
        template.button_create_orderpoints()
        orderpoints = self._get_orderpoints(template)
        self.assertEqual(len(orderpoints), 3)
        self.assertEqual(
            orderpoints.mapped("product_id"), self.product | product2 | product3
        )

    def test_11_delays_with_bom(self):
        """Test purchase and produce delays of a manufactured product"""
        manufacture_route = self.env.ref("mrp.route_warehouse0_manufacture")
        component = self._create_product("Component Test", "COMP001", 10.0, delay=20)
        manufactured = self._create_product(
            "Manufactured Test",
            "MAN001",
            100.0,
            route_ids=[(6, 0, [manufacture_route.id])],
        )
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": manufactured.product_tmpl_id.id,
                "type": "normal",
                "produce_delay": 5,
                "bom_line_ids": [
                    (0, 0, {"product_id": component.id, "product_qty": 1})
                ],
            }
        )
        # purchase delay is the max delay of the BOM components
        self.assertEqual(
            manufactured._get_purchase_delay(location=self.stock_location), 20
        )
        # produce delay is the BOM delay plus the components one
        self.assertEqual(
            manufactured._get_produce_delay(location=self.stock_location), 5
        )
        self.assertEqual(
            manufactured.with_context(
                location=self.stock_location.id
            )._get_purchase_delay(),
            20,
        )
