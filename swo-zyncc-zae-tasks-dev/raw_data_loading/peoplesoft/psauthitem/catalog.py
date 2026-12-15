# %%
from functools import partial

from zae_data_models import oracle_db, peoplesoft

from raw_data_loading.peoplesoft import processors, regexes

fieldnames = [
    'CLASSID',
    'MENUNAME',
    'BARNAME',
    'BARITEMNAME',
    'PNLITEMNAME',
    'DISPLAYONLY',
    'AUTHORIZEDACTIONS',
    'SYSDATE',
]

MAPPINGS = [
    (
        peoplesoft.AuthItem,
        {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
    ),
    (
        oracle_db.Dual,
        {
            'SYSDATE': 'sysdate',
        },
    ),
]

SECTIONS = [
    {
        'name': 'PsAuthItem content',
        'regex': regexes.CONTENT_LINES,
        'processor': partial(
            processors.process_csv,
            fieldnames=fieldnames,
            mappings=MAPPINGS,
        ),
    },
]
