# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'HEADER_ID',
    'ORG_ID',
    'ORDER_TYPE_ID',
    'ORDER_NUMBER',
    'ORDER_SOURCE_ID',
    'SOURCE_DOCUMENT_TYPE_ID',
    'ORIG_SYS_DOCUMENT_REF',
    'SOURCE_DOCUMENT_ID',
    'PARTIAL_SHIPMENTS_ALLOWED',
    'CUST_PO_NUMBER',
    'SOLD_FROM_ORG_ID',
    'SOLD_TO_ORG_ID',
    'SHIP_FROM_ORG_ID',
    'SHIP_TO_ORG_ID',
    'INVOICE_TO_ORG_ID',
    'DELIVER_TO_ORG_ID',
    'ORDER_CATEGORY_CODE',
    'DROP_SHIP_FLAG',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.OeOrderHeadersAll,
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
        'name': 'OeOrderHeadersAll content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - OeOrderHeadersAll content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - OeOrderHeadersAll content',
                'regex': regexes.CONTENT_LINES_PLAIN_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
        ],
    },
]
