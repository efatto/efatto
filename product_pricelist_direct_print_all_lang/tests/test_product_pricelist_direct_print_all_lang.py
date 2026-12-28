# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import io
import zipfile
from xml.etree import ElementTree

from odoo import Command
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestProductPricelistDirectPrintAllLang(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("it_IT")
        cls.pricelist = cls.env["product.pricelist"].create(
            {
                "name": "Pricelist for test",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "3_global",
                            "percent_price": 5.0,
                            "compute_price": "percentage",
                        }
                    )
                ],
            }
        )
        cls.categ_stock = cls.env["product.category"].create(
            {"name": "Show stock", "show_stock_available": True}
        )
        cls.categ_no_stock = cls.env["product.category"].create({"name": "Hide stock"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test product",
                "default_code": "TEST",
                "categ_id": cls.categ_stock.id,
                "is_storable": True,
            }
        )
        cls.env["stock.quant"]._update_available_quantity(
            cls.product,
            cls.env["stock.warehouse"].search([], limit=1).lot_stock_id,
            7.0,
        )
        cls.product.product_tmpl_id.with_context(
            lang="it_IT"
        ).name = "Prodotto di prova"
        cls.product_no_stock = cls.env["product.product"].create(
            {
                "name": "Test product 2",
                "default_code": "TEST2",
                "categ_id": cls.categ_no_stock.id,
            }
        )
        cls.wiz = (
            cls.env["product.pricelist.print"]
            .with_context(
                active_model="product.pricelist",
                active_id=cls.pricelist.id,
            )
            .create(
                {
                    "show_all_langs": True,
                    "categ_ids": [
                        Command.set(
                            [
                                cls.categ_stock.id,
                                cls.categ_no_stock.id,
                            ]
                        )
                    ],
                }
            )
        )

    @staticmethod
    def _xlsx_strings(content):
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
        return [node.text or "" for node in root.iter() if node.tag.endswith("}t")]

    @staticmethod
    def _xlsx_numbers(content):
        namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            root = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        numbers = []
        for cell in root.iter(f"{namespace}c"):
            if cell.get("t") in (None, "n"):
                value = cell.find(f"{namespace}v")
                if value is not None and value.text:
                    numbers.append(float(value.text))
        return numbers

    def test_report_with_all_langs_and_stock(self):
        content, report_type = self.env["ir.actions.report"]._render(
            "product_pricelist_direct_print_xlsx.report", self.wiz.ids
        )
        self.assertEqual(report_type, "xlsx")
        strings = self._xlsx_strings(content)
        self.assertIn("Default Code", strings)
        self.assertNotIn("Description", strings)
        self.assertIn("TEST", strings)
        self.assertNotIn("[TEST] Test product", strings)
        self.assertIn("English (US)", strings)
        self.assertIn("Italian / Italiano", strings)
        self.assertIn("Test product", strings)
        self.assertIn("Prodotto di prova", strings)
        self.assertIn("Available till stock lasts", strings)
        self.assertIn("Not applicable", strings)
        self.assertIn(7.0, self._xlsx_numbers(content))
