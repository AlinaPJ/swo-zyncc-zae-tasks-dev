from functools import partial

from zae_data_models import sap

from raw_data_loading.sap.usmm_measurement_xml import processors, xpaths

SECTIONS = [
    {
        'name': 'Measurement result content',
        'xpath': xpaths.PASSTHROUGH,
        'valid_if': all,
        'matchers': [
            {
                'name': 'Header',
                'xpath': xpaths.HEADER,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'Sub-header',
                        'xpath': xpaths.SUB_HEADER,
                        'processor': partial(
                            processors.process_xpath_elements,
                            model=sap.MeasurementInformation,
                            mapping={
                                'Date': 'measurement_date',
                            },
                            optional_mapping={
                                'Time': 'measurement_time',
                                'Name': 'measurement_username',
                                'Version': 'xml_version',
                                'Program': 'file_version',
                                'Type': 'measurement_type',
                                'Inv': 'inv',
                            },
                        ),
                    },
                    {
                        'name': 'Senders address',
                        'xpath': xpaths.SENDER_ADDRESS,
                        'processor': partial(
                            processors.process_xpath_elements,
                            model=sap.MeasurementCorrespondence,
                            optional_mapping={
                                'Name': 'sender_name',
                                'Address1': 'address_1',
                                'Address2': 'address_2',
                                'Address3': 'address_3',
                                'EMail': 'sender_email',
                            },
                        ),
                    },
                    {
                        'name': 'Receivers address',
                        'xpath': xpaths.RECEIVER_ADDRESS,
                        'processor': partial(
                            processors.process_xpath_elements,
                            model=sap.MeasurementCorrespondence,
                            optional_mapping={
                                'Name': 'receiver_name',
                            },
                        ),
                    },
                ],
            },
            {
                'name': 'System information',
                'xpath': xpaths.PASSTHROUGH,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'System configuration',
                        'xpath': xpaths.SYSTEM_CONFIGURATION,
                        'processor': partial(
                            processors.process_xpath_elements,
                            model=sap.SystemConfiguration,
                            mapping={
                                'SystemNo': 'system_number',
                                'SAP_SID': 'sap_system_id',
                            },
                            optional_mapping={
                                'InstallationNo': 'installation_number',
                                'Release': 'system_release',
                                'Type': 'system_type',
                                'Database': 'system_database',
                                'HardwareKey': 'customer_key',
                            },
                        ),
                    },
                    {
                        'name': 'Installed components',
                        'xpath': xpaths.INSTALLED_COMPONENTS,
                        'processor': partial(
                            processors.process_xpath_elements,
                            model=sap.InstalledComponents,
                            mapping={
                                'Name': 'component_name',
                            },
                            optional_mapping={
                                'Release': 'release_code',
                                'PatchLevel': 'patch_level',
                            },
                        ),
                    },
                ],
            },
            {
                'name': 'Measurement statistics check',
                'xpath': xpaths.STATISTICS_CHECK,
                'processor': partial(
                    processors.process_xpath_elements,
                    model=sap.MeasurementStatistics,
                    mapping={
                        '../PartId': 'part_id',
                        'GenericId': 'stat_system_generic_id',
                    },
                    # Result elements differ per GenericId family: engine status results carry no Unit or Counter.
                    # The transformation only uses records with a Unit.
                    optional_mapping={
                        'Unit': 'unit',
                        'PerStart': 'period_start_date',
                        'PerEnd': 'period_end_date',
                        'Attribute1': 'status_check',
                        'Attribute2': 'attribute_2',
                        'Attribute3': 'attribute_3',
                        'Counter': 'counter',
                    },
                ),
            },
            {
                'name': 'Client information',
                'xpath': xpaths.CLIENT_INFORMATION,
                'processor': partial(
                    processors.process_xpath_elements,
                    model=sap.ClientData,
                    mapping={
                        'PartId': 'part_id',
                    },
                    optional_mapping={
                        'GenericId': 'client_system_generic_id',
                        'Name': 'client_name',
                        'Status': 'measured_status',
                        'SystemNo': 'system_number',
                        'SAP_CLIENT': 'client_id',
                        'DefUtype': 'defined_user_type',
                        'Productive': 'system_type_code',
                        'MeasNo': 'measure_number',
                        'Executor': 'executor',
                        'Date': 'measurement_date',
                        'Excluded': 'is_excluded_flag',
                        'Time': 'measurement_time',
                    },
                ),
            },
            {
                'name': 'User information',
                'xpath': xpaths.USER_INFORMATION,
                'processor': partial(
                    processors.process_xpath_elements,
                    model=sap.UserData,
                    mapping={
                        '../PartId': 'part_id',
                        'SAPUserId': 'sap_user_id',
                    },
                    optional_mapping={
                        'AccountId': 'account_id',
                        'ClassificationType': 'classification_type',
                        'CreationDate': 'creation_date',
                        'EMail': 'email',
                        'FirstName': 'first_name',
                        'LastName': 'last_name',
                        'LicenseType': 'license_type',
                        'LoginDate': 'last_login_date',
                        'PersonalObjects': 'personal_objects',
                        'PhoneNumber': 'phone_number',
                        'SAPCostCenter': 'sap_cost_center',
                        'Surcharge': 'surcharge',
                    },
                ),
            },
        ],
    },
]
