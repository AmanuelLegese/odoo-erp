import base64
import io
import json
import logging
import os
import random
import string
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from io import BytesIO

import barcode
import qrcode
import xlrd
from barcode.writer import ImageWriter
from minio import Minio
from botocore.exceptions import BotoCoreError, ClientError

from odoo import api, fields, models, _, http
from odoo.exceptions import UserError, ValidationError
import odoo
from odoo.http import request

from odoo.modules import get_module_path

_logger = logging.getLogger(__name__)

BARCODE_FORMAT = barcode.get_barcode_class("code128")
BARCODE_OPTIONS = {"write_text": False, "module_height": 8.0, "font_size": 8, "text_distance": 3.5}

class PPLeaders(models.Model):
    _name = "pp.leaders"
    _description = "Leaders"

    logo_field = fields.Binary(string="Embedded Logo Image", compute="_compute_image_from_file", store=False)
    approved_stamp_field = fields.Binary(string="Embedded Approved Stamp Image", compute="_compute_image_from_file", store=False)
    signature_field = fields.Binary(string="Embedded Signature Image", compute="_compute_image_from_file", store=False)
    leaders_id = fields.Many2one("pp.leaders", string="Self Reference", compute="_compute_leaders_id")
    qrcode_field = fields.Binary(string="Embedded QR Code Image", compute="_compute_qrcode_image", store=False)
    phone = fields.Char(string="Phone", related="phone_number", store=False)
    barcode_field = fields.Binary(string="Embedded Barcode Image", compute="_compute_barcode_image", store=False)
    def _compute_leaders_id(self):
        for record in self:
            record.leaders_id = record.id


    def _compute_image_from_file(self):
        # Use relative paths for better portability (e.g., in Docker)
        module_path = os.path.dirname(os.path.dirname(__file__))
        img_path = os.path.join(module_path, "static/src/img/logo.png")
        stamp_path = os.path.join(module_path, "static/src/img/approved.png")
        sig_path = os.path.join(module_path, "static/src/img/signiture.png")
        try:
            with open(img_path, "rb") as f:
                img_data = base64.b64encode(f.read())
            with open(stamp_path, "rb") as f:
                stamp_data = base64.b64encode(f.read())
            with open(sig_path, "rb") as f:
                sig_data = base64.b64encode(f.read())
            for record in self:
                record.logo_field = img_data
                record.approved_stamp_field = stamp_data
                record.signature_field = sig_data
        except Exception:
            for record in self:
                record.logo_field = False
                record.approved_stamp_field = False
                record.signature_field = False
    def _compute_barcode_image(self):
        for record in self:
            if not record.barcode:
                continue
            try:
                barcode_obj = BARCODE_FORMAT(record.barcode, writer=ImageWriter())
                barcode_image = io.BytesIO()
                barcode_obj.write(barcode_image, options=BARCODE_OPTIONS)
                barcode_image.seek(0)
                record.barcode_field = base64.b64encode(barcode_image.read()).decode("utf-8")
            except Exception as e:
                record.barcode_field = False

    def _compute_qrcode_image(self):
        for record in self:
            data_dict = {
                "name": record.first_name,
                "phone": record.phone_number,
                "membership_year": 2017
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
            qr_base64 = base64.b64encode(qr_bytes.read()).decode("utf-8")
            record.qrcode_field = qr_base64

    _order = """
        id desc,
        first_name asc,
        middle_name asc,
        last_name asc,
        sex asc,
        date_of_birth asc,
        age asc,
        email asc,
        phone_number asc,
        education asc,
        field_of_study asc,
        expert_experience asc,
        leader_experience asc,
        resp_in_gov asc,
        resp_in_organ asc,
        work_place asc,
        membership_year asc,
        status asc,
        monthly_income asc,
        monthly_fee asc
    """

    unique_id = fields.Char(string='መ/ቁ', compute='_compute_unique_id', copy=False, store=True)
    # Honorific Titles Translation Dictionary


    def _compute_unique_id(self):
        for record in self:
            if not record.unique_id:
                # Example: short UUID
                record.unique_id = str(uuid.uuid4()).split('-')[0]
                    
    TRANSLATION_DICT = {
        'ፕሮፌሰር': {'am': 'ፕሮፌሰር', 'or': 'Piroofeesaraa', 'ti': 'ፕሮፌሰር', 'so': 'Professor', 'af': 'Professor', 'en': 'Professor'},
        'ዶ/ር': {'am': 'ዶክተር', 'or': 'Doktoraa', 'ti': 'ዶክተር', 'so': 'Dooktar', 'af': 'Doktar', 'en': 'Doctor'},
        'አምባሳደር': {'am': 'አምባሳደር', 'or': 'Ambasaaddara', 'ti': 'አምባሳደር', 'so': 'Safaar', 'af': 'Ambasaador',
                   'en': 'Ambassador'},
        'ዶ/ር ኢንጂነር': {'am': 'ዶክተር ኢንጂነር', 'or': 'Doktoraa Injiinar', 'ti': 'ዶክተር ኢንጂነር', 'so': 'Dooktar Injineer',
                      'af': 'Doktar Injiniyer', 'en': 'Doctor Engineer'},
        'ኢንጂነር': {'am': 'ኢንጂነር', 'or': 'Injiinar', 'ti': 'ኢንጂነር', 'so': 'Injiineer', 'af': 'Injiniyer',
                  'en': 'Engineer'},
        'አቶ': {'am': 'አቶ', 'or': 'Obbo', 'ti': 'አቶ', 'so': 'Mudane', 'af': 'Caaqil', 'en': 'Mr.'},
        'ወ/ሮ': {'am': 'ወ/ሮ', 'or': 'Aaddee', 'ti': 'ወ/ሮ', 'so': 'Marwo', 'af': 'Akilto', 'en': 'Mrs.'},
        'ወ/ሪት': {'am': 'ወ/ሪት', 'or': 'Aaddeettii', 'ti': 'ወ/ሪት', 'so': 'Gabar', 'af': 'Fidail', 'en': 'Miss'},
    }

    # Language selection dictionary (keys)
    LANGUAGE_SELECTION = {
        'am': 'አማርኛ',
        'en': 'English',
        'or': 'አፋን ኦሮሞ',
        'so': 'ሶማሊኛ',
        'ti': 'ትግርኛ',
        'af': 'አፋርኛ',
        'si': 'ሲዳምኛ',
    }

    # Define the model fields
    sur_name = fields.Selection([  # Honorific titles
        ('ፕሮፌሰር', 'ፕሮፌሰር'),
        ('አምባሳደር', 'አምባሳደር'),
        ('ዶ/ር', 'ዶ/ር'),
        ('ዶ/ር ኢንጂነር', 'ዶ/ር ኢንጂነር'),
        ('ኢንጂነር', 'ኢንጂነር'),
        ('አቶ', 'አቶ'),
        ('ወ/ሮ', 'ወ/ሮ'),
        ('ወ/ሪት', 'ወ/ሪት')
    ], string="ማዕረግ", default='አቶ', tracking=True, required=False)

    db_language = fields.Selection(  # Language selection
        selection=[(key, value) for key, value in LANGUAGE_SELECTION.items()],
        string="Language",
        default='en',
        required=False,
        tracking=True
    )

    # Translated Title field with compute and stored in the database
    translated_title = fields.Char(string="Translated Title", compute="get_translated_title", store=True)

    # Function to get the translated honorific title based on selected language
    @api.depends('db_language', 'sur_name')
    def get_translated_title(self):
        """
        Fetch translated honorific title based on selected language and honorific title.
        """
        for record in self:
            lang = record.db_language or 'en'
            title_key = record.sur_name or 'ato'  # Default to 'ato' if not set
            translated_title = record.TRANSLATION_DICT.get(title_key, {}).get(lang,
                                                                              record.TRANSLATION_DICT.get(title_key,
                                                                                                          {}).get(
                                                                                  'en', title_key))
            record.translated_title = translated_title

    amharic_sur_name = fields.Selection([
        ('ፕሮፌሰር', 'ፕሮፌሰር'),
        ('ዶ/ር', 'ዶ/ር'),
        ('ኢንጂነር', 'ኢንጂነር'),
        ('አቶ', 'አቶ'),
        ('ወ/ሮ', 'ወ/ሮ'),
        ('ወ/ሪት', 'ወ/ሪት')

    ], string="ማዕረግ:", default='አቶ', tracking=True, required=False)
    first_name = fields.Char(string='ስም', tracking=True, required=False)
    amharic_first_name = fields.Char(string='ስም (በአማርኛ)', tracking=True, required=False)
    middle_name = fields.Char(string="የአባት ስም", tracking=True, required=False)
    amharic_middle_name = fields.Char(string="የአባት ስም (በአማርኛ)", tracking=True, required=False)
    last_name = fields.Char(string="የአያት ስም", tracking=True, required=False)
    amharic_last_name = fields.Char(string="የአያት ስም (በአማርኛ)", tracking=True, required=False)

    # Gender field
    sex = fields.Selection([
        ('ወንድ', 'ወንድ'),  # Male in Amharic
        ('ሴት', 'ሴት'),  # Female in Amharic
    ], string="ጾታ", default='ወንድ', tracking=True, required=False)


    # Translation dictionary for gender
    GENDER_TRANSLATION_DICT = {
        'ወንድ': {'am': 'ወንድ', 'or': 'Dhiira', 'ti': 'ወንድ', 'so': 'Lab', 'af': 'Gurree', 'en': 'Male'},
        'ሴት': {'am': 'ሴት', 'or': 'Dubartii', 'ti': 'ሴት', 'so': 'Dhedig', 'af': 'Dheddaa', 'en': 'Female'},
    }

    # Computed field for translated gender
    translated_gender = fields.Char(
        string="Translated Gender",
        compute='_compute_translated_gender',
        store=True
    )

    @api.depends('sex', 'db_language')
    def _compute_translated_gender(self):
        """Compute the translated gender based on selected language."""
        for record in self:
            gender_key = record.sex  # 'M' or 'F'
            language_code = record.db_language or 'en'  # Default to 'en' if not set

            # Fetch the translation from the dictionary
            if gender_key in self.GENDER_TRANSLATION_DICT:
                record.translated_gender = self.GENDER_TRANSLATION_DICT[gender_key].get(language_code, gender_key)
            else:
                record.translated_gender = gender_key

    amharic_sex = fields.Selection([
        ('ወንድ', 'ወንድ'),
        ('ሴት', 'ሴት')
    ], string="ጾታ (በአማርኛ):", default='ወንድ', tracking=True, required=False)

    date_of_birth = fields.Date(string="የትውልድ ዘመን", tracking=True, required=False)
    ethiopian_date_of_birth = fields.Char(string="የትውልድ ዘመን (ኢትዮጵያ)", compute='_compute_ethiopian_date_of_birth',
                                          store=True)
    age = fields.Integer(string='ዕድሜ', compute='_compute_age', tracking=True, store=True)

    # Compute function to convert Gregorian date of birth to Ethiopian date

    @api.depends('ethiopian_date_of_birth')
    def _compute_age(self):
        today = datetime.now().date()
        for leader in self:
            if leader.date_of_birth:
                dob_str = leader.date_of_birth.strftime('%Y')  # Convert datetime.date to string
                dob = datetime.strptime(dob_str, '%Y').date()
                age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                if age < 18:
                    raise ValidationError('Age below 18 is not valid.')
                elif age > 65:
                    raise ValidationError('Age above 65 is not valid.')
                else:
                    leader.age = age
            else:
                leader.age = 0

    email = fields.Char(string="ኢሜል", tracking=True)
    health_status = fields.Selection([
        ('ጤነኛ', 'ጤነኛ'),
        ('አካል ጉዳተኛ', 'አካል ጉዳተኛ')
    ], string="የጤንነት ሁኔታ", default='ጤነኛ', tracking=True, required=False)
    phone_number = fields.Char(string="ስልክ ቁጥር", tracking=True, required=False, readonly=False)
    education = fields.Selection([
        ('ፒ.ኤች.ዲ', 'ፒ.ኤች.ዲ'),
        ('ሁለተኛ ዲግሪ', 'ሁለተኛ ዲግሪ'),
        ('የመጀመሪያ ዲግሪ', 'የመጀመሪያ ዲግሪ'),
        ('TVET', 'TVET'),
        ('ከሁለተኛ ደረጃ በታች (1 -8)', 'ከሁለተኛ ደረጃ በታች (1 -8)'),
        ('ሁለተኛ ደረጃ (9 -12)', 'ሁለተኛ ደረጃ (9 -12)'),
        ('ዲፕሎማ', 'በዲፕሎማ'),
    ], string='የት/ት ደረጃ', default='የመጀመሪያ ዲግሪ', tracking=True, required=False)
    field_of_study = fields.Char(string="የት/ት መስክ", tracking=True, required=False)
    expert_experience = fields.Char(string="የባለሙያ የስራ ልምድ(በዓመት)", tracking=True)
    leader_experience = fields.Char(string="የአመራር የስራ ልምድ(በዓመት)", tracking=True, required=False)
    resp_in_gov = fields.Selection([
        ('የመንግስት ሰራተኛ', 'የመንግስት ሰራተኛ'),
        ('የግል', 'የግል'),
        ('መምህር', 'መምህር'),
        ('ተማሪ', 'ተማሪ'),
        ('ባለሀብት', 'ባለሀብት'),
        ('ላብ አደር', 'ላብ አደር'),
        ('አርሶ አደር', 'አርሶ አደር'),
        ('አርብቶ አደር', 'አርብቶ አደር'),
        ('ስራ ፈላጊ', 'ስራ ፈላጊ'),
        ('ጥቃቅንና አነሰተኛ', 'ጥቃቅንና አነሰተኛ')
    ], string="የስራ ሁኔታ", default='የመንግስት ሰራተኛ', tracking=True, required=False)

    RESP_GOV_TRANSLATION_DICT = {
        'የመንግስት ሰራተኛ': {'am': 'የመንግስት ሰራተኛ', 'or': 'Hojjetaa Mootummaa', 'ti': 'የመንግስት ሰራተኛ',
                        'en': 'Government Employee', 'so': 'Shaqaalaha Dawlada', 'af': 'Shaqaalaha Dawlada'},
        'የግል': {'am': 'የግል', 'or': 'Namoota dhuunfaa', 'ti': 'የግል', 'en': 'Private', 'so': 'Gaar ahaan',
                'af': 'Shaqaalahaa'},
        'መምህር': {'am': 'መምህር', 'or': 'Barsiisaa', 'ti': 'መምህር', 'en': 'Teacher', 'so': 'Macallin', 'af': 'Macallin'},
        'ተማሪ': {'am': 'ተማሪ', 'or': 'Barataa', 'ti': 'ተማሪ', 'en': 'Student', 'so': 'Arday', 'af': 'Arday'},
        'ባለሀብት': {'am': 'ባለሀብት', 'or': 'Abbaa Qabeenya', 'ti': 'ባለሀብት', 'en': 'Owner', 'so': 'Milkiyaa',
                  'af': 'Milkiyaa'},
        'ላብ አደር': {'am': 'ላብ አደር', 'or': 'Lab Ader', 'ti': 'ላብ አደር', 'en': 'Lab Ader', 'so': 'Lab Ader',
                   'af': 'Lab Ader'},
        'አርሶ አደር': {'am': 'አርሶ አደር', 'or': 'Arso Ader', 'ti': 'አርሶ አደር', 'en': 'Arso Ader', 'so': 'Arso Ader',
                    'af': 'Arso Ader'},
        'አርብቶ አደር': {'am': 'አርብቶ አደር', 'or': 'Arbito Ader', 'ti': 'አርብቶ አደር', 'en': 'Arbito Ader', 'so': 'Arbito Ader',
                     'af': 'Arbito Ader'},
        'ስራ ፈላጊ': {'am': 'ስራ ፈላጊ', 'or': 'Hoji Dorgomaa', 'ti': 'ስራ ፈላጊ', 'en': 'Job Seeker', 'so': 'Raadinta Shaqo',
                   'af': 'Raadinta Shaqo'},
        'ጥቃቅንና አነሰተኛ': {'am': 'ጥቃቅንና አነሰተኛ', 'or': 'Xiyyaafannoo fi xiqqaa', 'ti': 'ጥቃቅንና አነሰተኛ',
                        'en': 'Small and Minor', 'so': 'Yar iyo Xun', 'af': 'Yar iyo Xun'}

    }
    # Translated role function based on selected language
    resp_in_gov_translated = fields.Char(
        string="Translated Role",
        compute="_compute_translated_resp_in_gov",
        store=True,
        readonly=True
    )

    @api.depends('resp_in_gov', 'db_language')
    def _compute_translated_resp_in_gov(self):
        """
        Compute the translated role title based on selected language.
        """
        for record in self:
            lang = record.db_language or 'en'  # Default to English if language is not set
            role_key = record.resp_in_gov or 'የመንግስት ሰራተኛ'  # Default to 'Government Employee' if not set
            translated_role = self.RESP_GOV_TRANSLATION_DICT.get(role_key, {}).get(lang,
                                                                                   self.RESP_GOV_TRANSLATION_DICT.get(
                                                                                       role_key,
                                                                                       {}).get(
                                                                                       'en', role_key))
            record.resp_in_gov_translated = translated_role

    amharic_resp_in_gov = fields.Char(string="የስራ ሁኔታ (በአማርኛ)", tracking=True, required=False)
    # Translation dictionary for roles
    RESP_TRANSLATION_DICT = {
        'ፕሬዚዳንት': {
            'am': 'ፕሬዚዳንት', 'or': 'Pirezidaantii', 'ti': 'ፕሬዚዳንት',
            'en': 'President', 'so': 'Madaxweynaha', 'af': 'Pirezidaantii'
        },
        'ም/ፕሬዚዳንት': {
            'am': 'ም/ፕሬዚዳንት', 'or': 'Pirezidaantii Dursa', 'ti': 'ም/ፕሬዚዳንት',
            'en': 'Vice President', 'so': 'Madaxweynaha ku-xigeenka', 'af': 'Pirezidaantii ku-xigeenka'
        },
        'ስራ አስፈጻሚ': {
            'am': 'ስራ አስፈጻሚ', 'or': 'Hojii Raawwachiisaa', 'ti': 'ስራ አስፈጻሚ',
            'en': 'Executive Director', 'so': 'Agaasimaha Fulinta', 'af': 'Maamulaha Fulinta'
        },
        'ም/ቤት አባል': {
            'am': 'ማዕከላዊ ኮሚቴ', 'or': 'Komitiin Guddinaa', 'ti': 'ማዕከላዊ ኮሚቴ',
            'en': 'Central Committee', 'so': 'Guddi Dhexe', 'af': 'Komishinii Guddinaa'
        },
        'የኮሚሽን አባል': {
            'am': 'የኮሚሽን አባል', 'or': 'Miseensota Komishinii', 'ti': 'የኮሚሽን አባል',
            'en': 'Commission Member', 'so': 'Xubinta Guddiga', 'af': 'Xubinta Komishinii'
        },
        'አባል': {
            'am': 'አባል', 'or': 'Miseensa', 'ti': 'አባል',
            'en': 'Member', 'so': 'Xubin', 'af': 'Miseensa'
        },
        'Miseensa': {
            'am': 'አባል', 'or': 'Miseensa', 'ti': 'አባል',
            'en': 'Member', 'so': 'Xubin', 'af': 'Miseensa'
        }
    }

    # Language selection options
    LANGUAGE_SELECTION = {
        'am': 'አማርኛ',
        'en': 'English',
        'or': 'አፋን ኦሮሞ',
        'so': 'ሶማሊኛ',
        'ti': 'ትግርኛ',
        'af': 'አፋርኛ',
        'si': 'ሲዳምኛ',
    }

    # Role in the party
    resp_in_organ = fields.Selection(
        selection=[
            ('ፕሬዚዳንት', 'ፕሬዚዳንት'),
            ('ም/ፕሬዚዳንት', 'ም/ፕሬዚዳንት'),
            ('ስራ አስፈጻሚ', 'ስራ አስፈጻሚ'),
            ('ም/ቤት አባል', 'ም/ቤት አባል'),
            ('የኮሚሽን አባል', 'የኮሚሽን አባል'),
            ('አባል', 'አባል'),
            ('Miseensa', 'Miseensa'),
        ],
        string="በፓርቲው ያለው ኃላፊነት",
        default='አባል',
        tracking=True,
        required=False
    )

    # Translated role field
    translated_resp_in_organ = fields.Char(
        string="Translated Role",
        compute="_compute_translated_resp_in_organ",
        store=True,
        readonly=True
    )

    @api.depends('resp_in_organ', 'db_language')
    def _compute_translated_resp_in_organ(self):
        for record in self:
            lang = record.db_language or 'en'
            role_key = record.resp_in_organ or 'አባል'
            # Safely get the translated role
            translated_role = self.RESP_TRANSLATION_DICT.get(role_key, {}).get(
                lang, self.RESP_TRANSLATION_DICT.get(role_key, {}).get('en', role_key)
            )
            record.translated_resp_in_organ = translated_role
    amharic_resp_in_organ = fields.Char(string="በፓርቲው ያለው ኃላፊነት (በአማርኛ)", tracking=True, required=False)
    organized_place = fields.Selection([
        ('በመስሪያ ቦታ', 'በመስሪያ ቦታ'),
        ('በመስኖሪያ ቦታ', 'በመኖሪያ ቦታ')
    ], string='የተደራጀበት ቦታ', default='በመስሪያ ቦታ', tracking=True, required=False)
    amharic_organized_place = fields.Selection([
        ('በመስሪያ ቦታ', 'በመስሪያ ቦታ'),
        ('በመስኖሪያ ቦታ', 'በመኖሪያ ቦታ')
    ], string='የተደራጀበት ቦታ (በአማርኛ)', default='በመስሪያ ቦታ', tracking=True, required=False)

    work_place = fields.Char(string="የሚሰራበት ተቋም", tracking=True, required=False)

    amharic_work_place = fields.Char(string="የሚሰራበት ተቋም (በአማርኛ)", tracking=True, required=False)

    membership_year = fields.Integer(string="የአባልነት ዘመን", tracking=True, required=False)

    residence_wereda = fields.Char(string="የሚኖሩበት ወረዳ", tracking=True, required=False)
    amharic_residence_wereda = fields.Char(string="የሚኖሩበት ወረዳ (በአማርኛ)", tracking=True, required=False)

    residence_zone = fields.Char(string="የሚኖሩበት ዞን", tracking=True, required=False)
    amharic_residence_zone = fields.Char(string="የሚኖሩበት ዞን (በአማርኛ)", tracking=True, required=False)

    residence_kebele = fields.Char(string="የሚኖሩበት ቀበሌ", tracking=True, required=False)
    amharic_residence_kebele = fields.Char(string="የሚኖሩበት ቀበሌ (በአማርኛ)", tracking=True, required=False)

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
    monthly_income = fields.Float(string='በወር የሚያገኘው የተጣራ ደመወዝ', tracking=True, required=False)
    monthly_fee = fields.Float(string='ወራዊ የአባላት መዋጮ', compute='_compute_monthly_fee', tracking=True, store=True)


    resitration_type = fields.Selection([
        ('እንደ አዲስ የተመዘገበ', 'እንደ አዲስ የተመዘገበ'),
        ('በዝውውር የመጣ', 'በዝውውር የመጣ'),
        ('ከአባል ወደ አመራር የመጣ', 'ከአባል ወደ አመራር የመጣ'),
        ('other', 'other')
    ], string='የምዝገባው አይነት', default='እንደ አዲስ የተመዘገበ', tracking=True, required=False)
    current_status = fields.Selection([
        ('በስራ ላይ ያለ', 'በስራ ላይ ያለ'),
        ('ተግሳጽ', 'ተግሳጽ'),
        ('የቃል ማስጠንቀቅያ', 'የቃል ማስጠንቀቅያ'),
        ('የጽሁፍ ማስጠንቀቅያ', 'የጽሁፍ ማስጠንቀቅያ'),
        ('ከኃላፊነት ማገድ', 'ከኃላፊነት ማገድ'),
        ('ከኃላፊነት ማንሳት', 'ከኃላፊነት ማንሳት'),
        ('ወደ ፓርቲ የተዛወረ', 'ወደ ፓርቲ የተዛወረ'),
        ('በግምገማ ዝቅ የተደረገ', 'በግምገማ ዝቅ የተደረገ'),
        ('በዲሲፕሊን ከአባልነት የታገደ', 'በዲሲፕሊን ከአባልነት የታገደ'),
        ('በፍቃዱ ከአባልነት የለቀቀ', 'በፍቃዱ ከአባልነት የለቀቀ'),
        ('በትህምርት ላይ ያለ', 'በትህምርት ላይ ያለ'),
        ('በሞት የተለየ', 'በሞት የተለየ')
    ], string='አሁን ያለበት ሁኔታ', default='በስራ ላይ ያለ', tracking=True, required=False)
    # image = fields.Image(string="ፎቶ")

    file_upload = fields.Binary(string='የት/ት ማስረጃ(CV)', tracking=True)
    active = fields.Boolean(string="የአመራሩ ሁኔታ", default="True")
    status = fields.Selection(selection=[
        ("Draft", "Draft"),
        ("Pending", "Pending"),
        ("Approved", "Approved")], tracking=True, default="Draft")

    @api.constrains('first_name', 'middle_name', 'last_name', 'age', 'work_place')
    def _check_duplicate(self):
        for record in self:
            duplicate = self.search([
                ('first_name', '=', record.first_name),
                ('middle_name', '=', record.middle_name),
                ('last_name', '=', record.last_name),
                ('age', '=', record.age),
                ('work_place', '=', record.work_place),
                ('id', '!=', record.id)
            ])
            if duplicate:
                raise ValidationError("Duplicate record found with the same details.")

    # Method to read and encode the image file
    def get_image_from_file(self, file_path):
        if not file_path or not os.path.exists(file_path):
            return False
        try:
            with open(file_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode("utf-8")
        except Exception as e:
            _logger.warning("Could not read image file %s: %s", file_path, e)
            return False

    has_image = fields.Boolean('Active', default=False, store=True, readonly=False)
    image = fields.Image(string="Image", store=True)  # User uploads the image
    image_url = fields.Char(string="Image URL", store=True)  # URL stored in MinIO
    image_view = fields.Image(string="Image", compute="_compute_image_from_minio", store=False)  # Fetched for display
    profile_pic_field = fields.Binary(string="Embedded Profile Image", compute="_compute_profile_image_from_file")

    def _compute_image_from_minio(self):
        try:
            for record in self:
                client = self.get_minio_client()
                found = client.bucket_exists('pp-image')
                if found:
                    print("Bucket already exists")
                else:
                    print("Bucket not found")
                data = client.get_object('pp-image', record.image_url)

                # Read the binary data from the object
                binary_data = data.read()

                # Convert the binary data to base64
                base64_image = base64.b64encode(binary_data).decode('utf-8')

                record.image_view = base64_image
        except Exception as e:
            print({"error": e})
            file_path = os.path.join(get_module_path('ppid_origin'), 'static/src/img/pic.jpeg') if get_module_path('ppid_origin') else ''
            for record in self:
                record.image_view = record.get_image_from_file(file_path)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # if not vals.get("barcode") or vals["barcode"] == "New":
            #     vals["barcode"] = uuid.uuid4().hex

            if vals["image"]:
                client = self.get_minio_client()
                bin_data = base64.b64decode(vals["image"])
                file_type, extension = self.get_file_type_extension(vals["image"])
                fsize = len(bin_data)
                # fname = f'{vals["name"]}-{datetime.timestamp(datetime.now())}.pdf'
                filename = f'leaders/{vals["first_name"]}-{datetime.timestamp(datetime.now())}{extension}'

                with io.BytesIO(bin_data) as bin_data_io:
                    client.put_object('pp-image',
                                      # 'videos/'+ fname + '.mp4',
                                      filename,
                                      bin_data_io,
                                      fsize,
                                      file_type)
                    vals["image_url"] = filename
                    # vals["image"] = None
            # Check if the image is provided, and set the has_image field
            if vals.get('image'):
                vals['has_image'] = True
            else:
                vals['has_image'] = False
        return super().create(vals_list)

    def write(self, vals):
        for record in self:
            if vals.get("image"):
                # Handle image upload during update
                bin_data = base64.b64decode(vals["image"])
                file_type, extension = self.get_file_type_extension(vals["image"])
                fsize = len(bin_data)
                fullname = record.first_name
                if vals.get("first_name"):
                    fullname = vals["first_name"]
                filename = f'leaders/{fullname}-{datetime.timestamp(datetime.now())}{extension}'

                # Check if the old file exists and delete it
                if record.image_url:
                    client = self.get_minio_client()
                    try:
                        client.remove_object('pp-image', record.image_url)
                    except S3Error as e:
                        print(f"Error deleting file: {e}")

                # Upload the new file to MinIO
                client = self.get_minio_client()
                with io.BytesIO(bin_data) as bin_data_io:
                    client.put_object(
                        'pp-image',
                        filename,
                        bin_data_io,
                        fsize,
                        file_type
                    )

                # Update the stored MinIO URL
                vals["image_url"] = filename
                # vals["image"] = None
            if 'image' in vals:
                vals['has_image'] = bool(vals['image'])

        return super().write(vals)

    def unlink(self):
        for record in self:
            # Handle file deletion when the record is deleted
            if record.image_url:
                client = self.get_minio_client()
                try:
                    client.remove_object('pp-image', record.image_url)
                except S3Error as e:
                    print(f"Error deleting file: {e}")
        return super().unlink()

    @api.model
    def get_minio_client(self):
        host = '127.0.0.1'
        access_key = 'PdlmTrUR94JBivcoAKsA'
        secret_key = 'gE9m5FnUtD0E55m5IzHpN8ELNSKxsbLmKOgkpFB5'
        if not all((host, access_key, secret_key)):
            raise exceptions.UserError('Incorrect configuration of MinIO')
        return Minio(
            host,
            access_key=access_key,
            secret_key=secret_key,
            secure=False
        )

    @api.model
    def get_file_type_extension(self, base64_string):
        """
        Attempts to determine the file type and a corresponding extension from a Base64-encoded string.

        Parameters:
        - base64_string (str): The Base64-encoded string.

        Returns:
        - file_type (str): The type of the file (e.g., image/jpeg).
        - extension (str): A likely file extension based on the file type.
        """

        # Decode the Base64 string to bytes
        try:
            decoded_bytes = base64.b64decode(base64_string)
        except base64.binascii.Error:
            return "Failed to decode Base64 string", None

        # Determine the file type using mimetypes and imghdr for more accurate image type detection
        file_type = mimetypes.guess_type("unused_filename", strict=False)[0]  # Strict=False to allow for more types
        if not file_type and decoded_bytes[:10]:  # If mimetypes fails, try imghdr for images
            file_type = imghdr.what(None, decoded_bytes)
            if file_type:
                # Map imghdr result to a MIME type
                image_types_map = {
                    "rgb": "image/x-rgb",
                    "gif": "image/gif",
                    "pbm": "image/x-portable-bitmap",
                    "pgm": "image/x-portable-graymap",
                    "ppm": "image/x-portable-pixmap",
                    "tiff": "image/tiff",
                    "rast": "image/cmu-raster",
                    "xbm": "image/x-xbitmap",
                    "jpeg": "image/jpeg",  # Also includes jpg
                    "bmp": "image/bmp",
                    "png": "image/png",
                    "webp": "image/webp",
                    "exr": "image/x-exr"
                }
                file_type = image_types_map.get(file_type, f"image/{file_type}")

        # Infer the file extension from the file type
        if file_type:
            extension = mimetypes.guess_extension(file_type, strict=False)
            if extension is None:  # Fallback for less common types
                extension_map = {
                    "image/x-rgb": ".rgb",
                    "image/x-portable-bitmap": ".pbm",
                    "image/x-portable-graymap": ".pgm",
                    "image/x-portable-pixmap": ".ppm",
                    "image/cmu-raster": ".rast",
                    "image/x-xbitmap": ".xbm",
                    "image/x-exr": ".exr"
                }
                extension = extension_map.get(file_type, "")
        else:
            extension = None

        return file_type, extension

    @api.depends('date_of_birth')
    def _compute_ethiopian_date_of_birth(self):
        for record in self:
            gregorian_date_of_birth = record.date_of_birth
            if gregorian_date_of_birth:
                ethiopian_year = gregorian_date_of_birth.year - 8 if (
                                                                             gregorian_date_of_birth.year % 4) == 3 else gregorian_date_of_birth.year - 8
                ethiopian_month = gregorian_date_of_birth.month
                ethiopian_day = gregorian_date_of_birth.day
                record.ethiopian_date_of_birth = f"{ethiopian_year}-{ethiopian_month}-{ethiopian_day}"
            else:
                record.ethiopian_date_of_birth = False

    # Compute function to calculate age in Ethiopian years
    @api.depends('date_of_birth')
    def _compute_age(self):
        for record in self:
            if record.date_of_birth:
                current_year = fields.Date.context_today(self).year
                ethiopian_current_year = current_year - 8 if (current_year % 4) == 3 else current_year - 7
                ethiopian_birth_year = record.date_of_birth.year - 8 if (
                                                                                record.date_of_birth.year % 4) == 3 else record.date_of_birth.year - 7
                age = ethiopian_current_year - ethiopian_birth_year
                record.age = age if age >= 18 else 0
                if age < 18:
                    raise ValidationError('Age below 18 is not valid.')
                elif age > 65:
                    raise ValidationError('Age above 65 is not valid.')

            else:
                record.age = 0

    # _sql_constraint =[
    #     ('unique_nmae', 'unique("first_name")','This name is existed')
    # ]

    # Add a constraint to ensure membership_year is a 4-digit number
    @api.constrains('membership_year')
    def _check_membership_year(self):
        current_year = datetime.now().year
        for record in self:
            if record.membership_year and (record.membership_year < 1983 or record.membership_year > current_year):
                raise ValidationError(
                    "Membership year must be a 4-digit number starting from 1983 and not greater than the current year.")

    _sql_constraints = [
        ('phone_number_unique', 'unique(phone_number)', 'አመራሩ ዳታቤዝ ላይ ከአሁን በፊት ተመዝግቧል፡፡ በድጋሜ መመዝገብ አይቻልም!')
    ]

    @api.constrains('phone_number')
    def _check_phone_number_unique(self):
        for record in self:
            if self.search_count([('phone_number', '=', record.phone_number), ('id', '!=', record.id)]) > 0:
                raise ValidationError('አመራሩ ዳታቤዝ ላይ ከአሁን በፊት ተመዝግቧል፡፡ በድጋሜ መመዝገብ አይቻልም!')

    @api.model
    def create(self, vals):
        # Explicitly check for phone number uniqueness
        if 'phone_number' in vals and vals.get('phone_number'):
            if self.search_count([('phone_number', '=', vals['phone_number'])]) > 0:
                raise ValidationError('አመራሩ ዳታቤዝ ላይ ከአሁን በፊት ተመዝግቧል፡፡ በድጋሜ መመዝገብ አይቻልም!')
        return super(PPLeaders, self).create(vals)

    def write(self, vals):
        # Explicitly check for phone number uniqueness
        if 'phone_number' in vals and vals.get('phone_number'):
            if self.search_count([('phone_number', '=', vals['phone_number']), ('id', '!=', self.id)]) > 0:
                raise ValidationError('አመራሩ ዳታቤዝ ላይ ከአሁን በፊት ተመዝግቧል፡፡ በድጋሜ መመዝገብ አይቻልም!')
        return super(PPLeaders, self).write(vals)


    def action_draft(self):
        for rec in self:
            print("In Side Draft Action")
            rec.write({
                'status': 'Draft'
            })

    def action_pending(self):
        for rec in self:
            print("In Side Pending Action")
            rec.write({
                'status': 'pending'
            })

    def action_Approved(self):
        for rec in self:
            print("In Side Approved Action")
            rec.write({
                'status': 'Approved'
            })

#     @api.model
#     def create(self, vals):
#         # Check if the cell_name count exceeds 25
#         if vals.get('basic_organ'):
#             basic_organ_id = vals['basic_organ']
#             if self.env['pp.leaders'].search_count([('basic_organ', '=', basic_organ_id)]) >= 210:
#                 raise exceptions.ValidationError(
#                     "በአባላት መተዳደሪያ ደንብ መሰረት የአንድ ህብረት ቁጥር ከ210 መብለጥ የለበትም፡፡ እባክዎ ሌላ ህብረት ያደራጁና ይመዝግቡ!!")
#         return super(PPLeaders, self).create(vals)
# 
#     def write(self, vals):
#         if 'basic_organ' in vals:
#             basic_organ_id = vals['basic_organ']
#         else:
#             # If 'cell_name' is not in the vals, it means the record is being updated without modifying the 'cell_name'.
#             # In that case, we use the existing 'cell_name' value.
#             basic_organ_id = self.cell_name.id if self.cell_name else False
# 
#         if basic_organ_id:
#             if self.env['pp.leaders'].search_count([('basic_organ', '=', basic_organ_id)]) >= 210:
#                 raise exceptions.ValidationError(
#                     "በአባላት መተዳደሪያ ደንብ መሰረት የአንድ ህብረት ቁጥር ከ210 መብለጥ የለበትም፡፡ እባክዎ ሌላ ህብረት ያደራጁና ይመዝግቡ!!")
#         return super(PPLeaders, self).write(vals)
# 
#     @api.model
#     def create(self, vals):
#         # Check if the cell_name count exceeds 25
#         if vals.get('cell_name'):
#             cell_name_id = vals['cell_name']
#             if self.env['pp.leaders'].search_count([('cell_name', '=', cell_name_id)]) >= 35:
#                 raise exceptions.ValidationError(
#                     "በአባላት መተዳደሪያ ደንብ መሰረት የአንድ ቤተሰብ ቁጥር ከ35 መብለጥ የለበትም፡፡ እባክዎ ሌላ ቤተሰብ ያደራጁና ይመዝግቡ!!")
#         return super(PPLeaders, self).create(vals)
# 
#     def write(self, vals):
#         if 'cell_name' in vals:
#             cell_name_id = vals['cell_name']
#         else:
#             # If 'cell_name' is not in the vals, it means the record is being updated without modifying the 'cell_name'.
#             # In that case, we use the existing 'cell_name' value.
#             cell_name_id = self.cell_name.id if self.cell_name else False
# 
#         if cell_name_id:
#             if self.env['pp.leaders'].search_count([('cell_name', '=', cell_name_id)]) >= 35:
#                 raise exceptions.ValidationError(
#                     "በአባላት መተዳደሪያ ደንብ መሰረት የአንድ ቤተሰብ ቁጥር ከ35 መብለጥ የለበትም፡፡ እባክዎ ሌላ ቤተሰብ ያደራጁና ይመዝግቡ!!")
#         return super(PPLeaders, self).write(vals)
# 
    id_payment = fields.Selection(
        [('paid', 'የከፈለ'), ('unpaid', 'ያልከፈለ')],
        string='የክፍያ ሁኔታ',
        default='unpaid',
        store=True
    )

    payment_amount = fields.Float(string="የመታወቂያ ክፍያ", default=350)
    payment_date = fields.Date(string="የከፈለበት ቀን", store=True, readonly=False)

    LANGUAGES = [
        ('አማርኛ', 'አማርኛ'),
        ('ትግርኛ', 'ትግርኛ'),
        ('አፋን ኦሮሞ', 'አፋን ኦሮሞ'),
        ('ሶማሊኛ', 'ሶማሊኛ'),
        ('አፋርኛ', 'አፋርኛ'),
        ('እግሊዘኛ', 'እግሊዘኛ'),
        ('si', 'ሲዳምኛ'),
    ]

    id_language = fields.Selection(
        selection=LANGUAGES,
        string='መታወቂያ የሚታተምበት ቋንቋ',
        default='አማርኛ',
        tracking=True
    )

    # @api.constrains('id_language')
    # def _check_language_permission(self):
    #     """Ensure user can select the language based on groups"""
    #     group_language_mapping = {
    #         'Leaders.group_amharic': 'አማርኛ',
    #         'Leaders.group_tigrigna': 'ትግርኛ',
    #         'Leaders.group_oromigna': 'አፋን ኦሮሞ',
    #         'Leaders.group_somali': 'ሶማሊኛ',
    #         'Leaders.group_afarigna': 'አፋርኛ',
    #         'Leaders.group_english': 'እግሊዘኛ',
    #         'Leaders.group_english': 'ሲዳምኛ',
    #     }
    #     allowed_languages = [
    #         lang for xml_id, lang in group_language_mapping.items()
    #         if self.env.ref(xml_id, raise_if_not_found=False) in self.env.user.groups_id
    #     ]

    #     for record in self:
    #         if record.id_language not in allowed_languages:
    #             raise ValidationError(_("You are not allowed to select the language %s") % record.id_language)

    # id_language = fields.Char(string="lan", default="New", readonly=True)
    id_printed = fields.Selection(
        [('printed', 'ታትሟል'), ('not_printed', 'አልታተመም')],
        string='የአባልነት መታወቂያ ሁኔታ',
        default='not_printed',
        store=True
    )
    printed = fields.Boolean(string='Printed', default=False)
    printed_status = fields.Selection([
        ('printed', 'Printed'),
        ('not_printed', 'Not Printed'),
    ], string='Printed Status', default='not_printed')
    print_count = fields.Integer(string="Print Count", default=0, tracking=True)
    last_printed = fields.Datetime(string="Last Printed On", tracking=True)

    lost_report = fields.Boolean(string="Lost Report", default=False)
    issue_date = fields.Date(string="Issue Date", default=fields.Date.context_today, required=False)
    expire_date = fields.Date(string="Expire Date", compute="_compute_expire_date", store=True)
    barcode = fields.Char(string="Barcode", default="New", readonly=True)
    barcode_field = fields.Binary(string="Embedded Barcode Image", compute="_compute_barcode_image", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("barcode") or vals["barcode"] == "New":
                # Generate unique barcode combining UUID and middle name
                unique_id = uuid.uuid4().hex
                age = vals.get("age", "").replace(" ", "")  # Remove spaces in the middle name
                vals["barcode"] = f"{unique_id}-{age}"  # Set combined barcode value
        return super(PPLeaders, self).create(vals_list)

    @api.depends("barcode")
    def _compute_barcode_image(self):
        """Generate and compute the barcode image."""
        for record in self:
            if not record.barcode:
                continue
            try:
                # Define the barcode class and format
                BARCODE_FORMAT = barcode.get_barcode_class("code128")
                options = {
                    "write_text": False,
                    "module_height": 8.0,
                    "font_size": 8,
                    "text_distance": 3.5,
                }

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
    def _compute_expire_date(self):
        for record in self:
            if record.issue_date:
                record.expire_date = record.issue_date + timedelta(days=5 * 365)

    @api.model
    def get_certificate_data(self):
        # Retrieve leader details for the certificate
        return {
            'name': self.first_name + ' ' + self.middle_name + ' ' + self.last_name,
            'training': "aman",
            'date_of_birth': self.date_of_birth,
            'age': self.age,
            'work_place': self.work_place,
        }

    def print_certification(self):
        return self.env.ref('pp_leaders.leader_certificate_report').report_action(self)


class WorkExperience(models.Model):
    _name = "pp.leader.work_experience"
    _description = "PP Leader Work Experience"

    name = fields.Char(string="Organization Name", required=False)
    position = fields.Char(string="Position", required=False)
    start_date = fields.Date(string="Start Date", required=False)
    end_date = fields.Date(string="End Date", required=False)
    display_end_date = fields.Char(
        string="Display End Date", compute="_compute_display_end_date", store=True
    )

    @api.depends("end_date")
    def _compute_display_end_date(self):
        for record in self:
            if record.end_date:
                record.display_end_date = record.end_date.strftime("%Y-%m-%d")
            else:
                record.display_end_date = "Present"
