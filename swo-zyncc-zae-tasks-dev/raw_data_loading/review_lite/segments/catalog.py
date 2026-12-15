# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.segments import processors, regexes

SECTIONS = [
    {
        'name': 'Segments',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Partitioned DBA Segments',
                'regex': regexes.SECTION,
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.DbaObjects,
                            {
                                'OWNER': 'owner',
                                'SEGMENT_TYPE': 'object_type',
                                'SEGMENT_NAME': 'object_name',
                                'PARTITION_MIN': 'subobject_name',
                            },
                        ),
                        (
                            oracle_db.DbaObjects,
                            {
                                'OWNER': 'owner',
                                'SEGMENT_TYPE': 'object_type',
                                'SEGMENT_NAME': 'object_name',
                                'PARTITION_MAX': 'subobject_name',
                            },
                        ),
                        (
                            oracle_db.Dual,
                            {
                                'SYSDATE': 'sysdate',
                            },
                        ),
                    ],
                ),
            },
        ],
    },
]
