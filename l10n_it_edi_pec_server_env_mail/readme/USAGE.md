- Configure the company for PEC e-invoicing (*Use PEC for e-invoicing*, an
  outgoing and an incoming PEC server, the SdI PEC address).
- Configure the server with ``running_env = prod`` to send for real; with any
  other value (or no value at all, which defaults to ``test``),
  ``server_env_mail`` disables the outgoing e-mails.
- With ``running_env`` not ``prod`` the send is refused, and the reason
  (*The e-invoice was not sent: outgoing e-mails are blocked by
  server_env_mail because running_env is 'test' instead of 'prod'.*) is
  reported where the send was started:
  - the *Send to SDI* button posts it in the chatter of the invoice and leaves
    the invoice not sent;
  - the *Send* wizard on a single invoice stops with it as a blocking error;
  - a batch send (cron) posts it in the chatter of each invoice of the batch.
- No SdI transaction id is stored and the e-invoice is never reported as sent to
  the SdI: when ``running_env`` becomes ``prod`` the invoice can be sent
  normally.
- Exception: a send started from the Point of Sale, or by any
  ``account.move._generate_and_send()`` call (which falls back to the PDF on
  errors), still attaches the XML and sets *Sent* on the invoice, as core does
  for every upload error; the reason is posted in the chatter there too.
