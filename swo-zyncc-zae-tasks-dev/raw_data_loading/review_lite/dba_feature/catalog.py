# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading.review_lite.dba_feature import processors, regexes

SECTIONS = [
    {
        'name': '10g dba_feature_usage_statistics',
        'regex': regexes.SECTION,
        'processor': partial(
            processors.process_csv_with_header,
            mappings=[
                (
                    oracle_db.DbaFeatureUsageStatistics,
                    {
                        'DBID': 'dbid',
                        'NAME': 'name',
                        'VERSION': 'version',
                        'DETECTED_USAGES': 'detected_usages',
                        'TOTAL_SAMPLES': 'total_samples',
                        'CURRENTLY_USED': 'currently_used',
                        'FIRST_USAGE_DATE': 'first_usage_date',
                        'LAST_USAGE_DATE': 'last_usage_date',
                        'AUX_COUNT': 'aux_count',
                        'FEATURE_INFO': 'feature_info',
                        'LAST_SAMPLE_DATE': 'last_sample_date',
                        'LAST_SAMPLE_PERIOD': 'last_sample_period',
                        'SAMPLE_INTERVAL': 'sample_interval',
                        'DESCRIPTION': 'description',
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
]
