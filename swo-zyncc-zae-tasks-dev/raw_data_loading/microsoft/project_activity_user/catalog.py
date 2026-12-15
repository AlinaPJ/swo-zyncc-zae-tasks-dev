# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Display Name': 'display_name',
    'Last Activity Date': 'last_activity_date',
    'Other Activity': 'other_activity',
    'Projects Visited (Desktop)': 'projects_visited_desktop',
    'Projects Visited (Web)': 'projects_visited_web',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'Tasks Created (Web)': 'tasks_created_web',
    'Tasks Edited (Web)': 'tasks_edited_web',
    'User Principal Name': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'M365 Project Activity User',
        'header': [
            'display_name',
            'last_activity_date',
            'other_activity',
            'projects_visited_desktop',
            'projects_visited_web',
            'report_period',
            'report_refresh_date',
            'tasks_created_web',
            'tasks_edited_web',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.ProjectActivityUser,
        ),
    },
]
