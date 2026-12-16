The PEC sender of the Italian e-invoices replaces the IAP proxy: the XML file
is sent as an e-mail to the SdI through the configured PEC server(*).

In a non production environment the module ``server_env_mail`` replaces
``ir.mail_server.send_email`` with a no-op returning ``False``, so no e-mail
leaves the server. The PEC send path does not check that return value and
reports the e-invoice as sent anyway, with a fake transaction id: the invoice
stays in *Processing* and no SdI notification can ever arrive.

This module makes the block explicit: when ``running_env`` is not ``prod``, the
send is refused with an error that names the real cause, so nothing is sent to
the SdI and the invoice is not marked as sent (see *Usage* for the Point of
Sale exception).

(*) Requires the modules ``l10n_it_edi_pec`` and ``server_env_mail``.
