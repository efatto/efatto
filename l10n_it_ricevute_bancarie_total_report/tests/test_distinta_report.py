# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, fields
from odoo.tests import TransactionCase


class TestDistintaReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Debtor customer"})
        cls.slip = cls.env["riba.slip"].create(
            {
                "name": "TEST/SBF/001",
                "registration_date": fields.Date.today(),
                "line_ids": [
                    Command.create(
                        {
                            "sequence": 1,
                            "partner_id": cls.partner.id,
                            "due_date": fields.Date.today(),
                            "bank_id": False,
                        }
                    )
                ],
            }
        )

    def test_render_slip_without_bank(self):
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_it_riba_oca.print_slip_qweb", self.slip.ids
        )
        self.assertIn(b"Distinta SBF", html)
