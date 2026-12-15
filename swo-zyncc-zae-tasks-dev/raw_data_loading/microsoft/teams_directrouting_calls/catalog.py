# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'AAD ObjectId': 'aad_object_id',
    'Administrative Units': 'administrative_units',
    'Azure region for Media': 'azure_region_for_media',
    'Azure region for Signaling': 'azure_region_for_signaling',
    'Call Direction': 'call_direction',
    'Call type': 'call_type',
    'Callee Number': 'callee_number',
    'Caller Number': 'caller_number',
    'CorrelationId': 'correlation_id',
    'Display Name': 'display_name',
    'Duration (seconds)': 'duration_seconds',
    'End time': 'end_time',
    'External Country': 'external_country',
    'Failure time': 'failure_time',
    'Final Microsoft subcode': 'final_microsoft_subcode',
    'Final SIP code': 'final_sip_code',
    'Final SIP Phrase': 'final_sip_phrase',
    'Invite time': 'invite_time',
    'Media bypass': 'media_bypass',
    'SBC FQDN': 'sbc_fqdn',
    'Shared correlation ID': 'shared_correlation_id',
    'Start time': 'start_time',
    'Success': 'success',
    'UPN': 'upn',
    'User country': 'user_country',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Transfer or Correlation ID',
]

SECTIONS = [
    {
        'name': 'M365 Teams Phone Direct Routing Calls',
        'header': [
            'aad_object_id',
            'administrative_units',
            'azure_region_for_media',
            'azure_region_for_signaling',
            'call_direction',
            'call_type',
            'callee_number',
            'caller_number',
            'correlation_id',
            'display_name',
            'duration_seconds',
            'end_time',
            'external_country',
            'failure_time',
            'final_microsoft_subcode',
            'final_sip_code',
            'final_sip_phrase',
            'invite_time',
            'media_bypass',
            'sbc_fqdn',
            'shared_correlation_id',
            'start_time',
            'success',
            'upn',
            'user_country',
        ],
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.TeamsPhoneDirectRoutingCalls,
        ),
    },
]
