# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Active Usage Days for All Apps': 'active_usage_days',
    'Active usage days': 'active_usage_days',
    'Display Name': 'display_name',
    'Display name': 'display_name',
    'Last Activity Date': 'last_activity_date',
    'Last activity date of Copilot Agent (UTC)': 'last_activity_date_copilot_agent_utc',
    'Last activity date of Copilot Chat (web) (UTC)': 'last_activity_date_copilot_chat_web_utc',
    'Last activity date of Copilot Chat (work) (UTC)': 'last_activity_date_copilot_chat_work_utc',
    'Last activity date of Edge (UTC)': 'last_activity_date_edge_utc',
    'Last activity date of Excel (UTC)': 'last_activity_date_excel_copilot_utc',
    'Last activity date of Excel Copilot (UTC)': 'last_activity_date_excel_copilot_utc',
    'Last activity date of Loop Copilot (UTC)': 'last_activity_date_loop_copilot_utc',
    'Last activity date of Microsoft 365 Copilot (app) (UTC)': 'last_activity_date_m365_copilot_app_utc',
    'Last activity date of OneNote (UTC)': 'last_activity_date_onenote_copilot_utc',
    'Last activity date of OneNote Copilot (UTC)': 'last_activity_date_onenote_copilot_utc',
    'Last activity date of Outlook (UTC)': 'last_activity_date_outlook_copilot_utc',
    'Last activity date of Outlook Copilot (UTC)': 'last_activity_date_outlook_copilot_utc',
    'Last activity date of PowerPoint (UTC)': 'last_activity_date_powerpoint_copilot_utc',
    'Last activity date of PowerPoint Copilot (UTC)': 'last_activity_date_powerpoint_copilot_utc',
    'Last activity date of Teams (UTC)': 'last_activity_date_teams_copilot_utc',
    'Last activity date of Teams Copilot (UTC)': 'last_activity_date_teams_copilot_utc',
    'Last activity date of Word (UTC)': 'last_activity_date_word_copilot_utc',
    'Last activity date of Word Copilot (UTC)': 'last_activity_date_word_copilot_utc',
    'Last activity date': 'last_activity_date',
    'Prompts submitted for All Apps': 'prompts_submitted',
    'Prompts submitted': 'prompts_submitted',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'Report period': 'report_period',
    'Report refresh date': 'report_refresh_date',
    'User Principal Name': 'user_principal_name',
    'User guid': 'user_guid',
    'User principal name': 'user_principal_name',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Prompts submitted for Copilot Chat (work)',
    'Prompts submitted for Copilot Chat (web)',
]

SECTIONS = [
    {
        'name': 'M365 CoPilot Activity User Detail',
        'header': [
            'display_name',
            'last_activity_date',
            'last_activity_date_copilot_chat_web_utc',
            'last_activity_date_copilot_chat_work_utc',
            'last_activity_date_edge_utc',
            'last_activity_date_excel_copilot_utc',
            'last_activity_date_loop_copilot_utc',
            'last_activity_date_m365_copilot_app_utc',
            'last_activity_date_onenote_copilot_utc',
            'last_activity_date_outlook_copilot_utc',
            'last_activity_date_powerpoint_copilot_utc',
            'last_activity_date_teams_copilot_utc',
            'last_activity_date_word_copilot_utc',
            'report_period',
            'report_refresh_date',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.CoPilotActivityUserDetail,
        ),
    },
]
