# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import Form, tagged, users

from odoo.addons.mail.tests.common import MailCommon


@tagged("post_install", "-at_install")
class TestMailComposerKeepRecipients(MailCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"].with_context(
            mail_create_nolog=True,
            mail_create_nosubscribe=True,
            mail_notrack=True,
        )
        cls.target_partner = Partner.create(
            {
                "name": "Composer Target",
                "email": "composer.target@example.com",
            }
        )
        cls.specific_partner = Partner.create(
            {
                "name": "Composer Specific",
                "email": "composer.specific@example.com",
            }
        )
        cls.specific_template = cls.env["mail.template"].create(
            {
                "name": "Composer specific recipients template",
                "model_id": cls.env["ir.model"]._get_id("res.partner"),
                "use_default_to": False,
                "email_to": cls.specific_partner.email_formatted,
                "partner_to": False,
            }
        )
        cls.default_template = cls.specific_template.copy(
            default={
                "use_default_to": True,
                "email_to": False,
                "partner_to": False,
            }
        )
        cls.specific_template_copy = cls.specific_template.copy()
        cls.default_template_copy = cls.default_template.copy()

    @users("employee")
    def test_mail_composer_comment_wtpl_change_recipients(self):
        """Picking a template updates the composer recipients only when there
        are none yet or when the template holds specific recipients."""
        cases = [
            (
                False,
                False,
                self.specific_template,
                self.specific_partner,
                "No template -> specific recipients",
            ),
            (
                self.partner_employee,
                self.specific_template,
                self.specific_template_copy,
                self.specific_partner,
                "Specific recipients -> specific recipients",
            ),
            (
                self.partner_employee,
                self.specific_template,
                self.default_template,
                self.partner_employee,
                "Specific recipients -> default recipients, composer recipients kept",
            ),
            (
                False,
                False,
                self.default_template,
                self.target_partner,
                "No template -> default recipients",
            ),
            (
                False,
                self.default_template,
                self.default_template_copy,
                self.target_partner,
                "Default recipients -> default recipients",
            ),
            (
                self.partner_employee,
                self.default_template,
                self.default_template_copy,
                self.partner_employee,
                "Default recipients -> default recipients, composer recipients kept",
            ),
            (
                self.partner_employee,
                self.default_template,
                self.specific_template,
                self.specific_partner,
                "Default recipients -> specific recipients",
            ),
            (
                False,
                self.specific_template,
                False,
                False,
                "Specific recipients -> no template",
            ),
            (
                False,
                self.default_template,
                False,
                False,
                "Default recipients -> no template",
            ),
        ]
        for (
            previous_partners,
            previous_template,
            new_template,
            expected_partners,
            case_name,
        ) in cases:
            with self.subTest(case=case_name):
                context = self._get_mail_composer_web_context(
                    self.target_partner, add_web=True
                )
                if previous_template:
                    context["default_template_id"] = previous_template.id
                if previous_partners:
                    context["default_partner_ids"] = previous_partners.ids
                composer_form = Form(
                    self.env["mail.compose.message"].with_context(**context)
                )
                composer_form.template_id = new_template or self.env["mail.template"]
                self.assertEqual(
                    sorted(composer_form.partner_ids.ids),
                    sorted((expected_partners or self.env["res.partner"]).ids),
                )
