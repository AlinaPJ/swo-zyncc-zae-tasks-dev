# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'LINE_ID',
    'ORG_ID',
    'HEADER_ID',
    'LINE_TYPE_ID',
    'LINE_NUMBER',
    'PRICING_QUANTITY',
    'SHIPPED_QUANTITY',
    'ORDERED_QUANTITY',
    'FULFILLED_QUANTITY',
    'SHIPPING_QUANTITY',
    'SHIP_FROM_ORG_ID',
    'SHIP_TO_ORG_ID',
    'SOLD_FROM_ORG_ID',
    'SOLD_TO_ORG_ID',
    'CUST_PO_NUMBER',
    'SHIPMENT_NUMBER',
    'ORIG_SYS_LINE_REF',
    'SOURCE_DOCUMENT_LINE_ID',
    'REFERENCE_LINE_ID',
    'REFERENCE_TYPE',
    'REFERENCE_HEADER_ID',
    'LINK_TO_LINE_ID',
    'ITEM_TYPE_CODE',
    'LINE_CATEGORY_CODE',
    'SOURCE_TYPE_CODE',
    'SPLIT_FROM_LINE_ID',
    'ORDER_SOURCE_ID',
    'ORIG_SYS_DOCUMENT_REF',
    'CALCULATE_PRICE_FLAG',
    'DROP_SHIP_FLAG',
    'SPLIT_BY',
    'LINE_SET_ID',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.OeOrderLinesAll,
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
        'name': 'OeOrderLinesAll content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - OeOrderLinesAll content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - OeOrderLinesAll content',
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
