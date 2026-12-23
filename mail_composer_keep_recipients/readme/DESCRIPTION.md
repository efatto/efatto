In Odoo 18.0 the message composer (`mail.compose.message`) replaces the
recipients already set on the wizard whenever a mail template is selected,
even when the template uses the record default recipients (`use_default_to`).

This module applies the fix of odoo/odoo#239679: when picking a template, a
template with specific recipients still replaces the composer recipients, while
a template using the default recipients only fills the composer when it has no
recipients yet; existing recipients are kept otherwise.
