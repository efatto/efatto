# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from datetime import datetime, time

from odoo import fields, models
from odoo.tools.date_utils import relativedelta


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    def _get_product_context(self, visibility_days=0):
        res = super()._get_product_context(visibility_days=visibility_days)
        procurement_days = self.company_id.procurement_days
        if procurement_days:
            horizon = datetime.combine(
                fields.Date.today()
                + relativedelta(days=procurement_days + visibility_days),
                time.max,
            )
            current = res.get("to_date")
            if current and fields.Datetime.to_datetime(current) < horizon:
                res["to_date"] = horizon
        return res
