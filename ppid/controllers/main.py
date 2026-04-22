from odoo import http, api
from odoo.http import request
from reportlab.graphics.barcode import code128
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,A7
from io import BytesIO
from reportlab.lib import colors
import base64
from odoo.modules.module import get_module_path
import os
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import mm


def fit_image(canvas_obj, image_path, page_size, border_color=None, border_width=0):
    """
    Fit image exactly to the PDF page size (no margins).
    The image will stretch or shrink to fill the page.
    """
    page_w, page_h = page_size
    try:
        img = ImageReader(image_path)
    except Exception:
        return

    try:
        canvas_obj.drawImage(
            image_path,
            0, 0,  # start from bottom-left
            width=page_w,
            height=page_h,
            preserveAspectRatio=False,  # stretch to fill exactly
            mask='auto'
        )
    except Exception:
        return

    # Optional border
    if border_color:
        canvas_obj.saveState()
        canvas_obj.setStrokeColor(border_color)
        canvas_obj.setLineWidth(border_width)
        canvas_obj.rect(0, 0, page_w, page_h, stroke=1, fill=0)
        canvas_obj.restoreState()

class PpidController(http.Controller):
    @http.route('/ppid/download/<int:record_id>', type='http', auth='user')
    def download_id(self, record_id, **kw):
        # Regenerate the PDF on the fly and return it as an attachment
        record = request.env['ppid.idsystem'].sudo().browse(record_id)
        if not record.exists():
            return request.not_found()

        # Build barcode value (same as model logic)
        try:
            barcode_value = f"{record.first_name[:2]}{record.last_name[:2]}{record.date_of_birth.strftime('%Y%m%d')}{record.gender[0].upper()}"
        except Exception:
            barcode_value = f"ppid_{record.id}"

        barcode = code128.Code128(barcode_value, barHeight=20*mm, barWidth=0.5)
        buffer = BytesIO()
        ID_CARD = (85.6 * mm, 54 * mm)
        c = canvas.Canvas(buffer, pagesize=ID_CARD)
        # Attempt to draw a front image (full-page) from the addon's static files.
        # Place front/back images at: addons/ppid/static/src/img/front.png and back.png
        # Resolve front image path inside the addon using get_module_path
        front_path = None
        try:
            mod_path = get_module_path('ppid')
            if mod_path:
                candidate = os.path.join(mod_path, 'static', 'src', 'img', 'front_astu.png')
                if os.path.exists(candidate):
                    front_path = candidate
        except Exception:
            front_path = None

        if front_path:
            try:
                # draw front image fitted into the page with margins, centered
                fit_image(c, front_path, ID_CARD)
                # overlay barcode on the front image so it's visible
                try:
                    # barcode.drawOn(c, 10*mm, A4[1] - 30*mm)
                    pass
                except Exception:
                    pass
            except Exception:
                # If drawing the fitted image fails, fallback to drawing the barcode
                try:
                    # barcode.drawOn(c, 10*mm, A4[1] - 30*mm)
                    pass
                except Exception:
                    pass
                pass
        else:
            try:
                # barcode.drawOn(c, 10*mm, A4[1] - 30*mm)
                pass
            except Exception:
                pass

        c.showPage()

        # Draw back image on page 2 if available
        back_path = None
        try:
            if mod_path:
                candidate = os.path.join(mod_path, 'static', 'src', 'img', 'back_astu.png')
                if os.path.exists(candidate):
                    back_path = candidate
        except Exception:
            back_path = None

        if back_path:
            try:
                # draw back image using fit_image so it also gets the same border behaviour
                fit_image(c, back_path, ID_CARD)
            except Exception:
                # nothing to do, leave page blank
                pass

        c.showPage()
        c.save()
        pdf_data = buffer.getvalue()
        buffer.close()

        filename = f"{barcode_value}.pdf"
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Disposition', f'attachment; filename="{filename}"'),
        ]
        return request.make_response(pdf_data, headers=headers)

    # Temporary debug route: public access so you can test the endpoint
    # without an authenticated session. This calls the same generator and
    # streams the PDF. Remove or tighten auth after debugging.
    @http.route('/ppid/debug_download/<int:record_id>', type='http', auth='public', csrf=False)
    def debug_download(self, record_id, **kw):
        return self.download_id(record_id, **kw)
    
    @api.depends('first_name', 'last_name', 'date_of_birth', 'gender')
    def _compute_barcode_value(self):
        for rec in self:
            if rec.first_name and rec.last_name and rec.date_of_birth and rec.gender:
                rec.barcode_value = f"{rec.first_name[:2]}{rec.last_name[:2]}{rec.date_of_birth.strftime('%Y%m%d')}{rec.gender[0].upper()}"
            else:
                rec.barcode_value = "UNKNOWN"
    
