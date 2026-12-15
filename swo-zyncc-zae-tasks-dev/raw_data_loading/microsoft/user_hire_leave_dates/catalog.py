# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Hire Date': 'hire_date',
    'Leave Date': 'leave_date',
    'User Principal Name': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'M365 User Hire Leave Dates',
        'header': [
            'hire_date',
            'leave_date',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.UserHireLeaveDates,
        ),
    },
]
