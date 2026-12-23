# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import models


class MailComposeMessage(models.TransientModel):
    _inherit = "mail.compose.message"

    def _compute_partner_ids(self):
        """Keep the recipients already set on the composer when the selected
        template only uses the record default recipients.

        A template with specific recipients (``use_default_to`` disabled) still
        replaces them, and a template using default recipients still fills them
        when the composer has none. The parent compute still runs for all
        records and the existing recipients are restored afterwards.
        """
        previous = [(composer, composer.partner_ids) for composer in self]
        res = super()._compute_partner_ids()
        for composer, partner_ids in previous:
            template = composer.template_id
            if (
                template
                and template.use_default_to
                and composer.composition_mode == "comment"
                and not composer.composition_batch
                and partner_ids
            ):
                composer.partner_ids = partner_ids
        return res
