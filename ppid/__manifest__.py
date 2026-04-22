{
    'name': 'Ppid Manager',
    'version': '19.0.1.0.0',
    'category': 'PPID',
    'summary': 'generate ppid massively',
    'depends': ['base'],
    'data': [
        'views/id_system_main.xml',  # your list/form views
        'views/button.xml',          # server action buttons
        'report/paperformat_idcard.xml',
        'report/id_card_template.xml',  # THIS must contain the <report> and template
        'security/ir.model.access.csv',
    ],
    'installable': True,
    'application': True,
}
