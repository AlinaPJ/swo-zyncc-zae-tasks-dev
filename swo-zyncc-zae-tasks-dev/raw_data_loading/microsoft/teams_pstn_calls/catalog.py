# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'AAD ObjectId': 'aad_object_id',
    'Administrative Units': 'administrative_units',
    'Call Direction': 'call_direction',
    'Call ID': 'call_id',
    'Call Type': 'call_type',
    'Caller ID': 'caller_id',
    'Capability': 'capability',
    'Charge': 'charge',
    'Conference ID': 'conference_id',
    'Connection Fee': 'connection_fee',
    'Currency': 'currency',
    'Destination Dialed': 'destination_dialed',
    'Destination Number': 'destination_number',
    'Domestic/International': 'domestic_international',
    'Duration Seconds': 'duration_seconds',
    'End Time': 'end_time',
    'External Country': 'external_country',
    'Number Type': 'number_type',
    'Operator': 'operator',
    'Source of Call Duration': 'source_of_call_duration',
    'Start Time': 'start_time',
    'UPN': 'upn',
    'UsageId': 'usage_id',
    'User Display Name': 'user_display_name',
    'User Location': 'user_location',
}


SECTIONS = [
    {
        'name': 'M365 Teams Phone PSTN Calls',
        'header': [
            'aad_object_id',
            'administrative_units',
            'call_direction',
            'call_id',
            'call_type',
            'caller_id',
            'capability',
            'charge',
            'conference_id',
            'connection_fee',
            'currency',
            'destination_dialed',
            'destination_number',
            'domestic_international',
            'duration_seconds',
            'end_time',
            'external_country',
            'number_type',
            'operator',
            'source_of_call_duration',
            'start_time',
            'upn',
            'usage_id',
            'user_display_name',
            'user_location',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.TeamsPhonePstnCalls,
        ),
    },
]
