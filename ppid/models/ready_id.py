import os
import logging
from odoo import models, fields, api, _
from reportlab.graphics.barcode import code128
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import base64
from io import BytesIO
from odoo.exceptions import UserError
import io
import uuid
import json
from datetime import datetime, timedelta
from datetime import date
from functools import lru_cache
import hashlib

# Define logger
_logger = logging.getLogger(__name__)

class IdSystemMain(models.Model):
    # Use a namespaced model name to follow Odoo conventions and match views
    _name = "ppid.idsystem"
    _auto = True
    _description = "Active ID requires"

    first_name = fields.Char(string="First Name")
    last_name = fields.Char(string="Last Name")
    date_of_birth = fields.Date(string="Date of Birth")
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string="Gender")
    created_at = fields.Datetime(string="Created At")
    updated_at = fields.Datetime(string="Updated At")
    deleted_at = fields.Datetime(string="Deleted At")

    # Fields

    @api.model_create_multi
    def create(self, vals_list):
        # Ensure created_at is set on creation for all records
        now = fields.Datetime.now()
        for vals in vals_list:
            vals.setdefault('created_at', now)
        records = super().create(vals_list)
        return records

    def write(self, vals):
        # Update updated_at timestamp on every write
        vals = dict(vals)
        vals['updated_at'] = fields.Datetime.now()
        return super().write(vals)

    def action_soft_delete(self):
        """Mark records as deleted by setting `deleted_at` timestamp.

        This performs a soft-delete so records remain in the database but are
        marked as deleted.
        """
        return self.write({'deleted_at': fields.Datetime.now()})

    def action_delete(self):
        """Permanently delete the record(s).

        Use with caution; this calls `unlink()` which removes records from DB.
        """
        return self.unlink()

    def action_restore(self):
        """Restore soft-deleted records by clearing `deleted_at`.

        This makes the record active again (undoes soft-delete).
        """
        return self.write({'deleted_at': False})
    
    def action_id(self):
        """Generate an ID Card PDF, save it on the record and return a download URL.

        Returns an `ir.actions.act_url` so the browser downloads the generated PDF.
        """
        self.ensure_one()
        record = self
        barcode_value = f"{record.first_name[:2]}{record.last_name[:2]}{record.date_of_birth.strftime('%Y%m%d')}{record.gender[0].upper()}"
        barcode = code128.Code128(barcode_value, barHeight=20*mm, barWidth=0.5)
        buffer = BytesIO()
        # Create a PDF canvas backed by the BytesIO buffer
        c = canvas.Canvas(buffer, pagesize=A4)
        # Draw the barcode onto the PDF canvas at position (x, y)
        barcode.drawOn(c, 10*mm, A4[1] - 30*mm)
        c.showPage()
        c.save()
        pdf_data = buffer.getvalue()
        buffer.close()

        # Instead of returning a data URL (which can cause browser issues/404s
        # and is awkward for large PDFs), route the download through our
        # controller which streams the PDF as an attachment.
        _logger.info(f"Generated ID Card for {record.first_name} {record.last_name}")
        return {
            'type': 'ir.actions.act_url',
            'url': f'/ppid/download/{record.id}',
            'target': 'new',
        }

    def action_ref(self):
            # self can be multiple records
            return self.env.ref('ppid.action_ppid_id_card_report').report_action(self)


    def action_g():
        pass
