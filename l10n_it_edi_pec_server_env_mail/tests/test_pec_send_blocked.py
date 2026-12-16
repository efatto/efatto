# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from contextlib import contextmanager
from unittest import mock

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import config

from odoo.addons.l10n_it_edi_pec.tests.common import TestItEdiPecCommon


@tagged("post_install_l10n", "post_install", "-at_install")
class TestPecSendBlocked(TestItEdiPecCommon):
    @contextmanager
    def _running_env(self, value):
        """Force the server state read by ``server_env.models.server.running``."""
        previous = config.get("running_env")
        config["running_env"] = value
        try:
            yield
        finally:
            if previous is None:
                config.pop("running_env", None)
            else:
                config["running_env"] = previous

    def _send(self, invoice):
        self.env["account.move.send"]._generate_and_send_invoices(invoice)

    def _chatter(self, invoice):
        return " ".join(invoice.message_ids.mapped("body"))

    def test_send_wizard_outside_prod_is_reported(self):
        """The send wizard stops with the reason and nothing is sent."""
        invoice = self._create_and_post_invoice()
        with self._running_env("test"):
            with self.assertRaises(UserError) as error:
                self._send(invoice)
        self.assertIn("blocked by server_env_mail", str(error.exception))
        self.assertFalse(invoice.l10n_it_edi_transaction)
        self.assertFalse(invoice.l10n_it_edi_state)
        self.assertFalse(invoice.l10n_it_edi_attachment_id)

    def test_send_wizard_in_prod_is_not_blocked(self):
        """In production the same wizard path sends the invoice."""
        invoice = self._create_and_post_invoice()
        with (
            self._running_env("prod"),
            mock.patch.object(
                type(self.env["ir.mail_server"]), "send_email", return_value="<msgid>"
            ),
        ):
            self._send(invoice)
        self.assertTrue(invoice.is_move_sent)
        self.assertEqual(invoice.l10n_it_edi_state, "processing")

    def test_send_button_outside_prod_is_reported(self):
        """The Send to SDI button reports the block instead of marking sent."""
        invoice = self._create_and_post_invoice()
        with self._running_env("test"):
            action = invoice.action_l10n_it_edi_send()
        self.assertEqual(action, {"type": "ir.actions.client", "tag": "reload"})
        self.assertIn("blocked by server_env_mail", self._chatter(invoice))
        self.assertFalse(invoice.is_move_sent)
        self.assertFalse(invoice.l10n_it_edi_state)
        self.assertFalse(invoice.l10n_it_edi_attachment_id)
