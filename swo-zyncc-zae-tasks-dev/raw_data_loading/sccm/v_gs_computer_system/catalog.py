# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'ResourceID': 'resource_id',
    'GroupID': 'group_id',
    'RevisionID': 'revision_id',
    'AgentID': 'agent_id',
    'TimeStamp': 'time_stamp',
    'AdminPasswordStatus0': 'admin_password_status',
    'AutomaticResetBootOption0': 'automatic_reset_boot_option',
    'AutomaticResetCapability0': 'automatic_reset_capability',
    'BootOptionOnLimit0': 'boot_option_on_limit',
    'BootOptionOnWatchDog0': 'boot_option_on_watch_dog',
    'BootROMSupported0': 'boot_rom_supported',
    'BootupState0': 'bootup_state',
    'Caption0': 'caption',
    'ChassisBootupState0': 'chassis_bootup_state',
    'CurrentTimeZone0': 'current_time_zone',
    'DaylightInEffect0': 'daylight_in_effect',
    'Description0': 'description',
    'Domain0': 'domain',
    'DomainRole0': 'domain_role',
    'FrontPanelResetStatus0': 'front_panel_reset_status',
    'InfraredSupported0': 'infrared_supported',
    'InitialLoadInfo0': 'initial_load_info',
    'InstallDate0': 'install_date',
    'KeyboardPasswordStatus0': 'keyboard_password_status',
    'LastLoadInfo0': 'last_load_info',
    'Manufacturer0': 'manufacturer',
    'Model0': 'model',
    'Name0': 'name',
    'NameFormat0': 'name_format',
    'NetworkServerModeEnabled0': 'network_server_mode_enabled',
    'NumberOfProcessors0': 'number_of_processors',
    'OEMLogoBitmap0': 'oem_logo_bitmap',
    'OEMStringArray0': 'oem_string_array',
    'PauseAfterReset0': 'pause_after_reset',
    'PowerManagementCapabilities0': 'power_management_capabilities',
    'PowerManagementSupported0': 'power_management_supported',
    'PowerOnPasswordStatus0': 'power_on_password_status',
    'PowerState0': 'power_state',
    'PowerSupplyState0': 'power_supply_state',
    'PrimaryOwnerContact0': 'primary_owner_contact',
    'PrimaryOwnerName0': 'primary_owner_name',
    'ResetCapability0': 'reset_capability',
    'ResetCount0': 'reset_count',
    'ResetLimit0': 'reset_limit',
    'Roles0': 'roles',
    'Status0': 'status',
    'SupportContactDescription0': 'support_contact_description',
    'SystemStartupDelay0': 'system_startup_delay',
    'SystemStartupOptions0': 'system_startup_options',
    'SystemStartupSetting0': 'system_startup_setting',
    'SystemType0': 'system_type',
    'ThermalState0': 'thermal_state',
    'TotalPhysicalMemory0': 'total_physical_memory',
    'UserName0': 'user_name',
    'WakeUpType0': 'wake_up_type',
}


SECTIONS = [
    {
        'name': 'v_GS_COMPUTER_SYSTEM',
        'header': [
            'resource_id',
            'domain',
            'manufacturer',
            'model',
            'name',
            'number_of_processors',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.VGsComputerSystem,
        ),
    },
]
