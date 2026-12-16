# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import (
    AccountEdiProxyError,
)
from odoo.addons.server_env.models.server import get_running_env


class AccountMove(models.Model):
    _inherit = "account.move"

    def _l10n_it_edi_pec_server_env_block_reason(self):
        """Return why the e-invoice cannot be sent currently, or False.

        Outside production ``server_env_mail`` replaces
        ``ir.mail_server.send_email`` with a no-op returning ``False``, so no
        e-mail can leave the server.
        """
        self.ensure_one()
        if not self.company_id.l10n_it_edi_use_pec:
            return False
        running_env = get_running_env()
        if running_env == "prod":
            return False
        return _(
            "The e-invoice was not sent: outgoing e-mails are blocked by "
            "server_env_mail because running_env is '%(running_env)s' "
            "instead of 'prod'.",
            running_env=running_env,
        )

    def action_l10n_it_edi_send(self):
        """Report the blocked send in the chatter instead of marking it sent.

        The standard action sets ``is_move_sent`` unconditionally after
        ``_l10n_it_edi_send``, which turns the refused send into a sent one.
        """
        self.ensure_one()
        reason = self._l10n_it_edi_pec_server_env_block_reason()
        if not reason:
            return super().action_l10n_it_edi_send()
        if self._l10n_it_edi_export_data_check():
            # A configuration error is more actionable than the environment
            # block: let the standard action report it first.
            return super().action_l10n_it_edi_send()
        self.l10n_it_edi_header = reason
        self.sudo().message_post(body=reason)
        return {"type": "ir.actions.client", "tag": "reload"}

    def _l10n_it_edi_upload(self, files):
        """Refuse the PEC send instead of letting it be reported as sent.

        ``l10n_it_edi_pec`` ignores the ``False`` returned by ``send_email``
        and reports the e-invoice as sent. Raising here makes
        ``_l10n_it_edi_send`` post the reason in the chatter and return it as
        the error of the invoice in the send wizard.

        The exception is ``AccountEdiProxyError`` rather than ``UserError``
        because ``_l10n_it_edi_send`` catches exactly that type per move: a
        ``UserError`` would abort the whole batch instead of reporting the
        single move.
        """
        self.ensure_one()
        if not files:
            return super()._l10n_it_edi_upload(files)
        reason = self._l10n_it_edi_pec_server_env_block_reason()
        if not reason:
            return super()._l10n_it_edi_upload(files)
        raise AccountEdiProxyError("SERVER_ENV", message=reason)
