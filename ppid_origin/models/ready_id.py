import base64
import io
import json
import logging
import os
import uuid
from datetime import datetime, date, timedelta
from io import BytesIO

import barcode
import qrcode
from barcode.writer import ImageWriter
from reportlab.graphics.barcode import code128
from reportlab.lib.units import mm

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from odoo.modules import get_module_path

_logger = logging.getLogger(__name__)

class IdSystemMain(models.Model):
    _name = "ppid.idsystem"
    _auto = False
    _description = "Active ID requires"

    # Fields
    leaders_id = fields.Many2one('pp.leaders', string="Leaders")
    # members_id = fields.Many2one('pp.members', string="Members")
    unique_id = fields.Char(string='መ/ቁ', store=True, readonly=True)
    sur_name = fields.Char(string="ማዕረግ", store=True, readonly=True)
    translated_title = fields.Char(string="ማዕረግ", store=True, readonly=True)
    amharic_sur_name = fields.Char(string="ማዕረግ", store=True, readonly=True)
    first_name = fields.Char(string="First Name", store=True, readonly=True)
    amharic_first_name = fields.Char(string="First Name (In Amharic)", store=True, readonly=True)
    middle_name = fields.Char(string="Middle Name", store=True, readonly=True)
    amharic_middle_name = fields.Char(string="Middle Name (In Amharic)", store=True, readonly=True)
    last_name = fields.Char(string="Last Name", store=True, readonly=True)
    amharic_last_name = fields.Char(string="Last Name (In Amharic)", store=True, readonly=True)

    amharic_sex = fields.Char(string="Sex (In Amharic)", store=True, readonly=True)

    leader_status = fields.Selection(
        [('active', 'Active'), ('inactive', 'Inactive')],
        string="Leader Status",
        default='active'
    )

    barcode = fields.Char(string="Barcode", default="New", readonly=True)
    sex = fields.Char(string="Sex", store=True, readonly=True)
    translated_gender = fields.Char(string="Sex", store=True, readonly=True)
    age = fields.Integer(string='ዕድሜ', tracking=True, store=True)
    # age = fields.Char(string="age", store=True, readonly=True)
    phone = fields.Char(string="Phone", store=True, readonly=True)
    membership_year = fields.Integer(string="የአባልነት ዘመን", tracking=True)

    organized_place = fields.Char(string='የተደራጀበት ቦታ', store=True, readonly=True)
    amharic_organized_place = fields.Char(string='የተደራጀበት ቦታ (በአማርኛ)', store=True, readonly=True)

    work_place = fields.Char(string='የስራ ቦታ', store=True, readonly=True)
    amharic_work_place = fields.Char(string='የስራ ቦታ (በአማርኛ)', store=True, readonly=True)

    resp_in_gov = fields.Char(string="በመንግስት ያለው ኃላፊነት", tracking=True)
    resp_in_gov_translated = fields.Char(string="በመንግስት ያለው ኃላፊነት", tracking=True)
    amharic_resp_in_gov = fields.Char(string="Resp in Gov (In Amharic)", store=True, readonly=True)

    resp_in_organ = fields.Char(string="በፓርቲ ያለው ኃላፊነት", tracking=True)
    translated_resp_in_organ = fields.Char(string="በፓርቲ ያለው ኃላፊነት", tracking=True)
    amharic_resp_in_organ = fields.Char(string="Resp in Org (In Amharic)", store=True, readonly=True)

    # work_place = fields.Char(string="የሚሰራበት ተቋም", tracking=True, required=True)
    # amharic_work_place = fields.Char(string="Work Place (In Amharic)", store=True, readonly=True)

    residence_zone = fields.Char(string="የሚኖሩበት ዞን", tracking=True, required=True)
    amharic_residence_zone = fields.Char(string="የሚኖሩበት ዞን (በአማርኛ)", tracking=True, required=True)

    residence_wereda = fields.Char(string="የሚኖሩበት ወረዳ", tracking=True, required=True)
    amharic_residence_wereda = fields.Char(string="የሚኖሩበት ወረዳ (በአማርኛ)", tracking=True, required=True)

    residence_kebele = fields.Char(string="የሚኖሩበት ቀበሌ", tracking=True, required=True)
    amharic_residence_kebele = fields.Char(string="የሚኖሩበት ቀበሌ (በአማርኛ)", tracking=True, required=True)

    english_sur_name = fields.Selection([
        ('Proffessor', 'Proffessor'),
        ('Dr', 'Dr'),
        ('Engineer', 'Engineer'),
        ('Mr', 'Mr'),
        ('Miss', 'Miss')

    ], string="Title:", default='Mr', tracking=True, required=False)
    english_first_name = fields.Char(string='ስም (English)', tracking=True, required=False)
    english_middle_name = fields.Char(string="የአባት ስም (English)", tracking=True, required=False)
    english_last_name = fields.Char(string="የአያት ስም (English)", tracking=True, required=False)

    english_sex = fields.Selection([
        ('Male', 'Male'),
        ('Female', 'Female')
    ], string="ጾታ (English):", default='Male', tracking=True, required=False)
    english_resp_in_gov = fields.Char(string="የስራ ሁኔታ (English)", tracking=True, required=False)
    english_resp_in_organ = fields.Char(string="በፓርቲው ያለው ኃላፊነት (English)", tracking=True, required=False)
    english_work_place = fields.Char(string="የሚሰራበት ተቋም (English)", tracking=True, required=False)
    english_residence_wereda = fields.Char(string="የሚኖሩበት ወረዳ (English)", tracking=True, required=False)

    english_residence_zone = fields.Char(string="የሚኖሩበት ዞን (English)", tracking=True, required=False)

    english_residence_kebele = fields.Char(string="የሚኖሩበት ቀበሌ (English)", tracking=True, required=False)

    #
    # basic_organ = fields.Many2one('pp.basic_organ', string="መሰረታዊ ድርጅት", store=True)
    # cell_name = fields.Many2one('pp.cell', string="ህዋስ", store=True)
    id_language = fields.Char(string="የID ቋንቋ", store=True, readonly=True)
    payment_amount = fields.Float(string="የመታወቂያ ክፍያ")
    payment_date = fields.Date(string="የከፈለበት ቀን", store=True)
    # printed_status = fields.Selection([
    #     ('not_printed', 'Not Printed'),
    #     ('printed', 'Printed')
    # ], string="Printed Status", default='not_printed')
    lost_report = fields.Boolean(string="Lost Report", default=False)
    image = fields.Image(string="ፎቶ")
    company_id = fields.Many2one('res.company', string='Company', required=True)
    create_date = fields.Datetime(string='Creation Date', readonly=True)
    write_date = fields.Datetime(string='Last Modification Date', readonly=True)

    # Fields for embedded images
    profile_pic_field = fields.Binary(string="Embedded Profile Image", compute="_compute_image_from_file", store=False)
    logo_field = fields.Binary(string="Embedded Logo Image", compute="_compute_image_from_file", store=False)
    barcode_field = fields.Binary(string="Embedded Barcode Image", compute="_compute_barcode_image", store=False)
    qrcode_field = fields.Binary(string="Embedded QR Code Image", compute="_compute_qrcode_image", store=False)
    signature_field = fields.Binary(string="Embedded Signature Image", compute="_compute_image_from_file", store=False)
    approved_stamp_field = fields.Binary(string="Embedded Approved Stamp Image", compute="_compute_image_from_file",
                                         store=False)



    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("barcode") or vals["barcode"] == "New":
                # Generate unique barcode combining UUID and middle name
                unique_id = uuid.uuid4().hex
                middle_name = vals.get("leaders_id", "").replace(" ", "")  # Remove spaces in the middle name
                vals["barcode"] = f"{unique_id}-{middle_name}"  # Set combined barcode value
        return super(IdSystemMain, self).create(vals_list)

    @api.depends("barcode")
    def _compute_barcode_image(self):
        """Generate and compute the barcode image."""
        for record in self:
            if not record.barcode:
                continue
            try:
                # Create barcode object
                barcode_obj = BARCODE_FORMAT(record.barcode, writer=ImageWriter())
                barcode_image = io.BytesIO()
                barcode_obj.write(barcode_image, options=options)

                # Convert barcode image to base64
                barcode_image.seek(0)
                record.barcode_field = base64.b64encode(barcode_image.read()).decode("utf-8")

            except Exception as e:
                raise UserError(f"Error generating barcode image: {str(e)}")

    @api.depends('issue_date')
    def compute_expire_date(self):
        for record in self:
            if record.issue_date:
                # Calculate expire_date as 5 years after issue_date
                record.expire_date = record.issue_date + timedelta(days=5 * 365)
            else:
                # Optionally handle cases with no issue_date
                record.expire_date = False  # or some default value if needed

    def _compute_image_from_file(self):
        """Compute the Base64 encoded images for profile, logo, signature, and stamp."""
        image_files = {
            'profile_pic_field': 'static/src/img/pic.jpeg',
            'logo_field': 'static/src/img/logo.jpg',
            'signature_field': 'static/src/img/signiture.png',
            'approved_stamp_field': 'static/src/img/approved.png',
        }
        for field, rel_path in image_files.items():
            path = os.path.join(get_module_path('ppid_origin'), rel_path) if get_module_path('ppid_origin') else False
            if path and os.path.exists(path):
                try:
                    with open(path, "rb") as image_file:
                        img_data = base64.b64encode(image_file.read()).decode("utf-8")
                        setattr(self, field, img_data)
                except Exception as e:
                    _logger.warning("Could not read image file %s: %s", path, e)
            else:
                _logger.warning("Image file not found: %s", rel_path)

    def _compute_qrcode_image(self):
        """Generate and compute the QR code image."""
        for record in self:
            data_dict = {
                "name": record.first_name,
                "phone": record.phone,
                "membership_year": record.membership_year
            }
            data = json.dumps(data_dict)
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(data)
            qr.make(fit=True)
            qr_image = qr.make_image(fill="black", back_color="white")
            qr_bytes = io.BytesIO()
            qr_image.save(qr_bytes, format="PNG")
            qr_bytes.seek(0)
            qr_base64 = base64.b64encode(qr_bytes.read()).decode('utf-8')
            record.qrcode_field = qr_base64

    issue_date = fields.Date(string='Issue Date', required=False)  # Issue date field
    expire_date = fields.Date(string='Expire Date', compute="compute_expire_date", required=True)

    # Define the printed_status field

    # printed_status = fields.Selection([('not_printed', 'Not Printed'), ('printed', 'Printed')], default='not_printed')
    print_count = fields.Integer(string="Print Count", default=0, tracking=True)
    last_printed = fields.Datetime(string="Last Printed On", tracking=True)

    
    # last_printed = fields.Datetime()
    # print_count = fields.Integer(default=0)
    
    
    
    printed_status = fields.Selection([
        ('not_printed', 'Not Printed'),
        ('printed', 'Printed')
    ], default='not_printed')

    def action_mark_printed(self):
        for rec in self:
            rec.printed_status = 'printed'

    def action_print_id_card(self):
        return self.env.ref('Leaders.report_id_card').report_action(self)
    
    
    
    @api.model
    def print_report_and_update_status(self):
        # Get selected records from context
        active_ids = self.env.context.get('active_ids', [])
        records = self.browse(active_ids)

        # Call the report (replace 'module.report_name' with your actual report)
        report_action = self.env.ref('Leaders.print_id_card').report_action(records)

        # Update printed status, last printed, and increment print count
        records.write({
            'printed_status': 'printed',
            'last_printed': datetime.now(),
            'print_count': records.mapped('print_count') and [c + 1 for c in records.mapped('print_count')] or 1
        })

        return report_action

    def mark_as_printed(self):
        for record in self:
            record.printed_status = 'printed'
            record.last_printed = datetime.now()
            record.print_count += 1



    def report_id_card(self):
        """Custom method to trigger the print of the ID card"""
        return {
            'type': 'ir.actions.report',
            'report_name': 'Leaders.print_id_card',
            'report_type': 'qweb-pdf',
            'model': 'ppid.idsystem',
            'res_id': self.id,
            'context': self._context,
        }

    def action_print_id_card(self):
        """Action for printing ID Card"""
        print("Printing ID Card for", self.unique_id)
        self.write({'printed_status': 'printed'})
        return self.report_id_card()

    def print_report_and_update_status(self):
        """Prints the report and updates the status to 'printed' for multiple records."""
        if not self:
            raise models.ValidationError("No records selected for printing.")
            # Update all selected records
        for record in self:
            # Check if the card has already been printed and is not lost
            if record.printed_status == 'printed' and not record.lost_report:
                raise models.ValidationError(
                    f"ID Card {record.unique_id} has already been printed and is not marked as lost. Cannot print again.")

        # Update all selected records
        for record in self:
            record.write({
                'printed_status': 'printed',
                'lost_report': False,
                'issue_date': datetime.now().date(),
                'expire_date': record.compute_expire_date(),
                'last_printed': fields.Datetime.now(),
                'print_count': record.print_count + 1,
            })

            # Add tracking message for each record
            # record.message_post(
            #     body=f"ID Card printed (Print #{record.print_count})",
            #     subtype_xmlid="mail.mt_note"
            # )

        return self.env.ref('Leaders.report_id_card').report_action(self)

    def report_lost_id(self):
        """Reset print status in the base table"""
        for record in self:
            # Get the leaders_id value and ensure it's an integer
            record.write({
                'printed_status': 'not_printed',
                'lost_report': True,
            })
            # record.flush()
        # Return action to reload the view
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def init(self):
        """Initialize the database view."""
        self._cr.execute("DROP VIEW IF EXISTS ppid_idsystem")
        self._cr.execute("""
            CREATE OR REPLACE VIEW ppid_idsystem AS (
                SELECT
                    CAST(lead.id AS INTEGER) AS id,
                    lead.id AS leaders_id,
                    1 AS company_id,
                    NULL AS members_id,
                    lead.unique_id AS unique_id,
                    lead.sur_name AS sur_name,
                    lead.translated_title AS translated_title,
                    lead.amharic_sur_name AS amharic_sur_name,
                    lead.first_name AS first_name,
                    lead.amharic_first_name AS amharic_first_name,
                    lead.middle_name AS middle_name,
                    lead.amharic_middle_name AS amharic_middle_name,
                    lead.last_name AS last_name,
                    lead.amharic_last_name AS amharic_last_name,
                    lead.sex AS sex,
                    lead.translated_gender AS translated_gender,
                    lead.age AS age,
                    lead.amharic_sex AS amharic_sex,
                    'active' AS leader_status,
                    lead.phone_number AS phone,
                    lead.membership_year AS membership_year,                    
                    lead.organized_place AS organized_place, 
                    lead.work_place AS work_place,
                    lead.amharic_work_place AS amharic_work_place,
                    lead.amharic_organized_place AS amharic_organized_place,                     
                    lead.amharic_resp_in_gov AS amharic_resp_in_gov,
                    lead.resp_in_gov AS resp_in_gov,
                    lead.resp_in_gov_translated AS resp_in_gov_translated,  
                    lead.resp_in_organ AS resp_in_organ,
                    lead.translated_resp_in_organ AS translated_resp_in_organ,

                    lead.amharic_resp_in_organ AS amharic_resp_in_organ,                 
                    lead.residence_zone AS residence_zone,
                    lead.amharic_residence_zone AS amharic_residence_zone,
                    lead.residence_wereda AS residence_wereda,
                    lead.amharic_residence_wereda AS amharic_residence_wereda,
                    lead.residence_kebele AS residence_kebele,
                    lead.amharic_residence_kebele AS amharic_residence_kebele,                    
                    lead.english_sur_name AS english_sur_name,
                    lead.english_first_name AS english_first_name,
                    lead.english_middle_name AS english_middle_name,
                    lead.english_last_name AS english_last_name,
                    lead.english_sex AS english_sex,
                    lead.english_resp_in_gov AS english_resp_in_gov,
                    lead.english_resp_in_organ AS english_resp_in_organ,
                    lead.english_work_place AS english_work_place,
                    lead.english_residence_wereda AS english_residence_wereda,                    
                    lead.english_residence_zone AS english_residence_zone,
                    lead.english_residence_kebele AS english_residence_kebele,                                       
                    lead.id_language AS id_language,
                    lead.payment_amount AS payment_amount,
                    lead.payment_date AS payment_date,
                    lead.id_printed AS printed_status,
                    lead.print_count AS print_count,
                    lead.last_printed AS last_printed,
                    lead.leader_experience AS leader_experience,
                    lead.create_date AS create_date,
                    lead.write_date AS write_date,
                    lead.issue_date AS issue_date,
                    lead.expire_date AS expire_date,
                    lead.barcode AS barcode,
                    lead.lost_report as lost_report,
                    lead.has_image AS has_image
                FROM pp_leaders lead
                WHERE lead.id_payment = 'paid' 

            );
        """)


"""
CASE 
                        WHEN lead.lost_report = 'true' THEN TRUE 
                        WHEN lead.lost_report = 'false' THEN FALSE 
                        ELSE NULL 
                    END AS lost_report
"""


# AND lead.id_printed = 'not_printed'
class LostId(models.Model):
    _name = "pplost.idcard"
    _description = "Lost Id card"
    _order = 'name'

    name = fields.Char(string="የጠፋበት አባል ስም", compute='_compute_name', store=True, readonly=False)
    leader_id = fields.Many2one('pp.leaders', string='የአባሉ ስም')

    id_number = fields.Char(string="የመታወቂያ ቁጥሩ", compute='_compute_id', store=True)
    company = fields.Char(string="የጠፋበት ተቋም", store=True)
    reason = fields.Selection([
        ('ተሰርቆ', 'ተሰርቆ'),
        ('ጠፍቶ', 'ጠፍቶ'),
        ('ተበላሽቶ', 'ተበላሽቶ')
    ], string='የጠፋበት ምክንያት', default='ጠፍቶ', tracking=True)
    renewal_payment = fields.Selection([
        ('paid', 'የከፈለ'),
        ('unpaid', 'ያልከፈለ')
    ], string='የክፍያ ሁኔታ', default='unpaid', store=True)

    # @api.depends('member_id,leader_id')
    # def _compute_id(self):
    #     for record in self:
    #         if(record.member_id):
    #          record.id_number = record.leader_id.id_number if record.leader_id else ''
    #         else:
    #           record.id_number = record.member_id.id_number if record.member_id else ''
    @api.depends('leader_id')
    def _compute_name(self):
        for record in self:
            record.name = record.leader_id.first_name if record.leader_id else ''