# +
from functools import partial

from zae_data_models import sap

from raw_data_loading.sap.usmm_measurement_txt import processors, regexes

# -

SECTIONS = [
    # line types can be interlaced; there's no easy way to separate the sections already from the catalog;
    # some of logic for identifying the line type has to be done in the processors;
    # this also means we cannot use the coverage mechanism reliably to detect new sections
    {
        'name': 'Measurement',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'Meas\.'),
        'processor': partial(
            processors.save_once_per_file_lines,
            model=sap.MeasurementInformation,
            mapping={
                'Meas. res.Date': 'measurement_date',
                'Meas. res.Time': 'measurement_time',
                'Meas. res.User Trans': 'measurement_username',
                'Meas. LAW Version': 'file_version',
                'Meas. res.Type': 'measurement_type',
            },
            required_fields={'measurement_type'},
        ),
    },
    {
        'name': 'Measurement statistics check',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'(Meas\. res\.Results|Meas. stat)'),
        'processor': partial(
            processors.save_measurement_result_lines,
            model=sap.MeasurementStatistics,
            mappings={
                'res_results': {
                    'line_type_key': 'Meas. res.Results  ',
                    'field_mappings': {
                        'IS': {
                            0: 'client_id',
                            3: 'repident',
                            4: 'counter',
                            5: 'period_start_date',
                            6: 'period_end_date',
                        },
                    },
                },
                'meas_stat': {
                    'line_type_key': 'Meas. stat',
                    'field_mapping': {
                        0: 'status_check',
                        1: 'attribute_2',
                    },
                },
            },
        ),
    },
    {
        'name': 'Senders and Receivers Address',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'Address'),
        'processor': partial(
            processors.save_once_per_file_lines,
            model=sap.MeasurementCorrespondence,
            mapping={
                'Address   Sender1': 'sender_name',
                'Address   Sender2': 'address_1',
                'Address   Sender3': 'address_2',
                'Address   Sender4': 'address_3',
                'Address   Email1': 'sender_email',
                'Address   Recipient1': 'receiver_name',
            },
        ),
    },
    {
        'name': 'System configuration',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'System'),
        'processor': partial(
            processors.save_once_per_file_lines,
            model=sap.SystemConfiguration,
            mapping={
                'System    System No.': 'system_number',
                'System    Inst. No.': 'installation_number',
                'System    Cust. Key': 'customer_key',
                'System    System ID': 'sap_system_id',
                'System    R/3 Rel.': 'system_release',
                'System    Status': 'system_type',
                'System    Database': 'system_database',
            },
        ),
    },
    {
        'name': 'Installed components',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'System    Inst.Komp'),
        'processor': partial(
            processors.save_hash_separated_lines,
            model=sap.InstalledComponents,
            line_key='System    Inst.Komp',
            mapping={
                0: 'release_code',
                1: 'patch_level',
                2: 'component_name',
            },
        ),
    },
    {
        'name': 'Clients',
        'regex': regexes.SECTION_STARTS_WITH.format(section=r'Clients'),
        'processor': partial(
            processors.save_client_data_lines,
            model=sap.ClientData,
            mappings={
                'clients_descript': {
                    'line_type_key': 'Clients   Descript  ',
                    'field_mapping': {
                        0: 'client_id',
                        1: 'system_type_code',
                        2: 'client_name',
                    },
                },
                'clients_excluded': {
                    'line_type_key': 'Clients   Excluded ',
                },
                'once_per_file': {
                    'field_mapping': {
                        'Meas. res.Time': 'measurement_time',
                        'Meas. res.Date': 'measurement_date',
                        'Meas. res.ID': 'measure_number',
                        'Meas. res.User Meas': 'executor',
                        'System    System No.': 'system_number',
                        'Usertypes Def UType': 'defined_user_type',
                    },
                },
            },
        ),
    },
    {
        'name': 'Userlist',
        'regex': regexes.SECTION_STARTS_WITH.format(
            section=r'(Userlist  tech\.data|Userlist  addr\.data|Userlist  Email\.add)',
        ),
        'processor': partial(
            processors.save_userlist_lines,
            model=sap.UserData,
            mappings={
                'tech_data': {
                    'line_type_key': 'Userlist  tech.data',
                    'field_mapping': {
                        (0, 3): 'generic_id',
                        (3, 12): 'sap_user_id',
                        (16, 2): 'license_type',
                        (21, 12): 'account_id',
                        (33, 8): 'creation_date',
                        (41, 8): 'last_login_date',
                        (49, 1): 'classification_type',
                        (62, 4): 'surcharge',
                        (66, 8): 'sap_cost_center',
                    },
                    'starting_line_expected_length': 66,
                    'overflow_line_expected_length': 8,
                },
                'addr_data': {
                    'line_type_key': 'Userlist  addr.data',
                    'field_mapping': {
                        (0, 3): 'generic_id',
                        (3, 12): 'sap_user_id',
                        (15, 30): 'first_name',
                        (45, 30): 'last_name',
                        (75, 16): 'phone_number',
                    },
                    'starting_line_expected_length': 91,
                },
                'email': {
                    'line_type_key': 'Userlist  Email.add',
                    'field_mapping': {
                        0: 'generic_id',
                        1: 'sap_user_id',
                        2: 'email',
                    },
                },
            },
        ),
    },
]
