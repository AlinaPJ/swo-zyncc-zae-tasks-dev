# %%
# General

PASSTHROUGH = r'(?P<content>[\w\W]+)'

# UNIX

SCRIPT_INFO = (
    r'\[BEGIN SCRIPT INFO\]\n'  # prevent unwrap
    r'(?P<content>[\w\W]*?\[END SCRIPT INFO\])'
)

SCRIPT_VERSION = r'^Script Version=(?P<version>\d+\.\d+)'

SCRIPT_NAME = r'^Script Name=(?P<name>.*)'

SCRIPT_USER = r'Script Command user=(?P<user>\w*)'

SCRIPT_END_TIME = r'^Script End Time=(?P<date>\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{1,2} .*)'

SYSTEM_INFO = (
    r'\[BEGIN SYSTEM INFO\]\n'  # prevent unwrap
    r'(?P<content>[\w\W]*?\[END SYSTEM INFO\])'
)

MACHINE_OS_RELEASE = (
    r'^Machine Name=(?P<machine>.+)\n'
    r'Operating System Name=(?P<os_name>.+)\n'
    r'Operating System Release=(?P<os_release>.+)'
)

STANDARD_SECTION = r'{section} ?\n(?P<body>[\w\W]*?)\n(?P<ending>{ending})'

STANDARD_SECTION_PASSTHROUGH = r'(?P<content>{section} ?\n[\w\W]*?\n{ending})'

STANDARD_SECTION_CONTENT_START = r'{section} ?\n(?P<body>{content}[\w\W]*?)\n(?P<ending>{ending})'

STANDARD_SECTION_LAST_LINE = r'{section} ?\n(?P<body>[\w\W]*?\n{ending}.*)'

STANDARD_SECTION_LAST_LINE_WITH_ENDING = r'{section} ?\n(?P<body>[\w\W]*?\n{last_line}.*\n){ending}'

CONTENT_GENERAL = r'{section} ?\n(?P<content>[\w\W]*?\n)(?P<ending>{ending})'

ZONENAME_SECTION = r'(?P<zonename>(/sbin/zonename)?\+ /sbin/zonename *\n(\+ )?ZONENAME=(?P<body>[\w\d]+))'

ZONEADM_WARNING = r'LMS-01103: WARNING:.*processor information is also needed for the global zone'

ZONEADM_SECTION = r'\+ /usr/sbin/zoneadm list -cp ?\s(?P<body>(.*:.*\s)+)\+* ?/usr'

ZONEADM_SECTION_WITHOUT_ERROR = r'\+ /usr/sbin/zoneadm list -cp ?\s(?!/)(?P<body>(.*:.*\s)+)\+? ?/usr'

ZONEADM_GENERAL = rf'(?P<content>({ZONEADM_WARNING}\n)?{ZONEADM_SECTION})'

ZONEADM_WARNING_SECTION = rf'{ZONEADM_WARNING}\n{ZONEADM_SECTION}'

ZONEADM_NOT_FOUND = r'\+ /usr/sbin/zoneadm list -cp ?\s(?=/)(?P<body>.*zoneadm: not found\n)\+? ?/usr'

DMIDECODE_ERROR = r'/usr/sbin/dmidecode command not executed - (?P<user>.*) insufficient privileges'

DMIDECODE = r'(?P<content>\+{1,2} (sudo )?/usr/sbin/dmidecode(.*\n)+\+{1,2} set \+xv)'

DMIDECODE_TABLE = (
    r'Handle (?P<handle>\dx[\d\w]+)\n\s'
    r'DMI type (?P<dmi_type>\d+), (?P<size>\d+) bytes.\n\s'
    r'(?P<decoded_dmi_type>[\w\s-]+\n)'
)

DMIDECODE_SECTIONS = (
    r'\+{1,2} (sudo )?/usr/sbin/dmidecode --type processor\n'
    r'(?P<dmidecode_processor>(.*\n)+)'
    r"(\+{1,2} ){1,2}((sudo )?/usr/sbin/dmidecode --type(\+ )? system\n?|egrep(\/usr\/sbin\/dmidecode)? (--color=auto )?-i(\/usr\/sbin\/dmidecode | '| --type )system information\|manufacturer\|product( --type|'| system)|/usr/sbin/dmidecodeegrep --type -i system system information\|manufacturer\|product)\n"
    r'(?P<dmidecode_system>(.*\n)+)(\+{1,2} set \+xv|\[END SYSTEM INFO\])'
)

DMIDECODE_TYPE1_TYPE4_FULL_TABLE = (
    r'\+{1,2} (sudo )?/usr/sbin/dmidecode ?\n'
    r'# dmidecode (?P<dmidecode>\d+\.\d+).*\n(.*\n)?'
    r'^SMBIOS (?P<smbios>\d+\.\d+(\.\d)?) present[\w\W]+?'
    r'(?P<dmidecode_system>Handle 0x[0-9A-Z]+\n\s+DMI type 1,((?!Handle)[\w\W]+?)+)(Handle 0x[0-9A-Z]+\n\s+DMI type [^4],((?!Handle).*\n)+)?'
    r'(?P<dmidecode_processor>(Handle 0x[0-9A-Z]+\n\s+DMI type 4,((?!Handle).*\n)+)+)(.*\n)+^\+{1,2} set \+xv'
)

DMIDECODE_TYPE1 = r'Manufacturer: (?P<manufacturer>.*)\s+Product Name: (?P<product_name>.*)'

DMIDECODE_TYPE4 = (
    r'# dmidecode (?P<dmidecode>\d+\.\d+)[\w\W]+SMBIOS (?P<smbios>\d+\.\d+(\.\d)?) present\.(\n#.+)*\n\n'
    r'((?P<body>[\w\W]+)\n\n)?'
)

DMIDECODE_TYPE4_DECODING_LINE1 = r'Handle (?P<handle>.+), DMI type (?P<dmi_type>\d+), (?P<size>\d+) bytes'

GETCONF_SECTION = (
    r'\+ /usr/bin/getconf MACHINE_MODEL\n'  # prevent unwrap
    r'(?P<machine_model>.+)'
)

HPVMSTATUS_NOT_FOUND_ERROR = r'(?P<content>^.+(/|\[\d+\]: )hpvmstatus:\s+not found.)'

HPVMSTATUS_NOT_RUNNING = r'(?P<content>^hpvmstatus: HPVM currently not running.)'

HPVMSTATUS_V_P = r'(?P<content>\+ /opt/hpvm/bin/hpvmstatus -V -P.* ?\n[\w\W]*?\n\+ /usr/sbin/setboot)'

HPVMSTATUS_V_SECTION_EACH = r'(?P<hpvmstatus_each>^Virtual Machine Name(.+\n)+)'

HPVMSTATUS_V_P_SECTION_EACH = (
    r'(?P<hpvmstatus_each>/opt/hpvm/bin/hpvmstatus -V -P (?P<machine_name>.+)\n'
    r'(.+\n\n?)+\n\[Network Interface Details\]\n'
    r'(.+\n\n?)+\n\[Misc Interface Details\]\n'
    r'(.+\n\n?)+)^\+'
)

HPVMSTATUS_V_P_SUBSECTIONS = r'(?P<subsection>\[{subsection}\]\n(?P<body>(^(?!\[).+\n\n?)+))'

HPVMSTATUS_V_P_SUBSUBSECTIONS = r'(?P<subsubsection>(.+\n)+)'

HPVMSTATUS_V_P_REMOTE_CONSOLE_INFO = r'\[Remote Console\]\n(?P<remote_console>.+)\n\n'

PARSTATUS = r'(?P<content>\[Complex\](\s+|.*)+)'

PARSTATUS_SUBSECTION_LINES = r'(?P<subsection>\[{subsection}\]\n\n?(?P<body>((?!^4294967295).+\n?)+))'

PARSTATUS_SUBSECTION_TABLE = (
    r'(?P<subsection>\[{subsection}\]\n\n?'
    r'(?P<header>((?!^=).+\n?)+)\n'
    r'(?P<format>(=|\s)+)\n'
    r'(?P<body>((?!^4294967295).+\n?)+))'
)

PARSTATUS_TABLE_HEADER = (
    r'(?P<subsection>\[{subsection}\]\n\n?'
    r'(?P<header>^{header})\n'
    r'(?P<format>(=|\s)+)\n'
    r'(?P<body>((?!^4294967295).+\n?)+))'
)

PARSTATUS_UNSUPPORTED_ERROR = r'(^Error: Unsupported platform\.|parstatus is not supported inside an HP 9000 container)'

PARSTATUS_PARTITIONABLE_ERROR = r'^Error: Cannot determine if platform is partitionable\.'

PARSTATUS_CONNECTION_ERROR = r'^Error: Failed to connect to target partition or complex\.'

PARSTATUS_RETRIEVING_ERROR = (
    r'^Error: System can be partitioned but does not support retrieving partition details from OA\.'
)

VMCFG = r'(?P<vmcfg>#### BEGIN OVM Config File:[\w\W]+#### END OVM Config File:.+)'

VMCFG_SECTION_EACH = (
    r'#### BEGIN OVM Config File:.+\n'
    r'OVM Config File: *(?P<ovm_config_file>.+)\n'
    r'(?P<vmcfg_body>[\w\W]+?)#### END OVM Config File:.+'
)

UUID_LINUX = (
    r'^\+ set \+xv\n'
    r'^UUID=(?P<uuid>[0-9a-fA-F]{8}\b-[0-9a-fA-F]{4}\b-[0-9a-fA-F]{4}\b-[0-9a-fA-F]{4}\b-[0-9a-fA-F]{12})$'
)

ERRPT = (
    r'\+ /usr/bin/errpt -a -J CLIENT_PMIG_STARTED,CLIENT_PMIG_DONE *\n'  # prevent unwrap
    r'(?P<content>[\w\W]+?)\+? ?/usr'
)

ERRPT_LPM = r'(?P<body>^---+[\w\W]+LABEL:\s+CLIENT_PMIG_STARTED[\w\W]+)^\+'

ERRPT_NO_OUTPUT = r'\+ tee /tmp/.+\n\+? ?/usr'

ERRPT_PMIG_EACH = (
    r'^-+\n'
    r'LABEL:\s+(?P<label>.*)\n'
    r'IDENTIFIER:\s+(?P<identifier>[0-9A-Z]+)\n+'
    r'Date/Time:\s+(?P<date_time>.*)\n'
    r'Sequence Number:\s+(?P<sequence_number>\d+)\n'
    r'Machine Id:\s+(?P<machine_id>[0-9A-Z]+)\n'
    r'Node Id:\s+(?P<node_id>.*)\n'
    r'Class:\s+(?P<class_type>.*)\n'
    r'Type:\s+(?P<type>.*)\n'
    r'WPAR:\s+(?P<wpar>.*)\n'
    r'Resource Name:\s+(?P<resource_name>.*)\n'
    r'+Description\n'
    r'(?P<description>.*)\n'
)

PRTCONF_SECTION = r'Operating System Name=AIX[\w\W]+\+ /usr/sbin/prtconf *\n(?P<body>[\w\W]+?)^\+*? ?/usr'

PRTCONF_GENERAL_INFO = r'(?P<general_info>(?P<body>^((?! \n).+\n)+)(^ ?\n(.+odmget[\w\W]+|en\d\n)?)Network Information)'

PRTCONF_NETWORK_INFO_GROUP = (
    r'(?P<network_information>Network Information\n(?P<body>[\w\W]+)\n *\nPaging Space Information)'
)

PRTCONF_PAGING_SPACE_INFO_GROUP = (
    r'(?P<paging_space_info>Paging Space Information\n(?P<body>[\w\W]+)\n *\nVolume Groups Information)'
)

PRTCONF_VOLUME_GROUPS_INFO_GROUP = (
    r'(?P<volume_groups>Volume Groups Information\n(?P<body>[\w\W]+)\n( *\n)?INSTALLED RESOURCE LIST)'
)

PRTCONF_INSTALLED_RESOURCES_LIST_GROUP = (
    r'INSTALLED RESOURCE LIST[\w\W]+'
    r'Model Architecture: *(?P<model_architecture>.+)\n'
    r' *Model Implementation: *(?P<model_implementation>.+)\n\t?\n'
    r'(?P<body>[\w\W]+)'
)

PRTCONF_INACTIVE_VGS = r'(?P<inactive_vgs_section>Inactive VGs\n=+\s*\n(?P<body>[\w\W]*?)\n=+\s*Active VGs)'

PRTCONF_ACTIVE_VGS = r'(?P<active_vgs_section>Active VGs\n=+\s*\n(?P<body>[\w\W]+))'

PRTCONF_ACTIVE_VOLUME_GROUPS = (
    r'(?P<name>.+):\nPV_NAME +PV STATE +TOTAL PPs +FREE PPs +FREE DISTRIBUTION *\n(?P<body>[\w\W]+?)\n='
)

PRTCONF_ACTIVE_VGS_WHEN_NOT_MENTIONED = r'(?P<volume_groups_info>=+\s*\n(?P<body>[\w\W]+))'

PRTCONF_ACTIVE_VGS_ERROR_CATCH = r'(?P<error_catch>\d+-\d+ *:.*)'

PRTDIAG_SECTION = (
    r'\+ /usr/sbin/prtdiag ?\n(?P<body>(?!prtdiag: not implemented on sun4v)[\w\W]*?)\n(?P<ending>\+ (/usr|set \+xv))'
)

PRTDIAG_ERROR = r'\+ /usr/sbin/prtdiag ?\n(?P<body>prtdiag: not implemented on sun4v)\n(?P<ending>\+ (/usr|set \+xv))'

PRTDIAG_SYSTEM_CONFIGURATION = r'System Configuration: *(?P<system_configuration>.+)'

PRTDIAG_MEMORY_SIZE = r'Memory size: *(?P<memory_size>.+)'

PRTDIAG_BIOS_CONFIGURATION = r'BIOS Configuration: *(?P<bios_configuration>.+)'

PRTDIAG_BMC_CONFIGURATION = r'BMC Configuration: *(?P<bmc_configuration>.+)'

PRTDIAG_SYSTEM_CLOCK_FREQUENCY = r'System [Cc]lock [Ff]requency: *(?P<system_clock_frequency>.+)'

PRTDIAG_ONBOARD_DEVICES = r'=+ *On-Board Devices *=+ *\n(?P<onboard_devices>(.+\n)+)'

PRTDIAG_FRU_STATUS = r'=+ *FRU Status *=+ *\n+(?P<fru_status>.+)'

PRTDIAG_VIRTUAL_CPUS = (
    r'=+ *Virtual CPUs *=+\n+(?P<header> *CPU ID +Frequency +Implementation +Status *)\n'
    r'(?P<format>-[- ]*)\n(?P<body>[\w\W]*?)\n\n'
)

PRTDIAG_CPUS = r'=+ *CPUs *=+\n+(?P<header>{header}\n)(?P<format>(-| )+\n)(?P<body>(.+\n)+)'

PRTDIAG_MEMORY_DEVICE_SOCKETS = r'=+ *Memory Device Sockets *=+\n+(?P<memory_device_sockets>(.+\n)+)'

PRTDIAG_IO_DEVICES = r'=+ *IO Devices *=+\n+{header}\n[- ]+\n(?P<io_devices>[\w\W]+?)(\n+[=+]|(?!\n)$)'

PRTDIAG_MEMORY_CONFIG_SEGMENT_TABLE = r'Segment Table: *\n-+ *\n[\w\W]+?-+ *\n(?P<segment_table>[\w\W]+?\n\n)'

PRTDIAG_MEMORY_CONFIG_BANK_TABLE = r'Bank Table: *\n-+ *\n[\w\W]+?-+ *\n(?P<bank_table>[\w\W]+?\n\n)'

PRTDIAG_MEMORY_CONFIG_MEMORY_MODULE_GROUPS = (
    r'Memory Module Groups: *\n-+ *\n[\w\W]+?-+ *\n(?P<segment_table>[\w\W]+?)\n(\n|\+ )'
)

PRTDIAG_PROCESSOR_SOCKETS = r'=+ * Processor Sockets *=+\n+(?P<processor_sockets>[\w\W]+?)\n\n'

PRTDIAG_PROCESSOR_SOCKETS_LINE = r'(?P<version>.+GHz) *(?P<location_tag>.+)'

PRTDIAG_UPGRADEABLE_SLOTS = r'=+ * Upgradeable Slots *=+\n+(?P<processor_sockets>[\w\W]+?)\n(\n|\+)'

PRTDIAG_ENVIRONMENTAL_STATUS = r'=+ * Environmental Status *=+\n+(?P<processor_sockets>[\w\W]+?)\n+[=+]'

POOLADM_SECTION_ALL = r'\+ /usr/sbin/pooladm ?\n(?P<content>[\w\W]*?)\n(?P<ending>\[END SYSTEM INFO\]|\+ set \+xv)'

POOLADM_SECTION = r'system default\n(?P<system_default>[\w\W]+?)\n\n(?P<pooladm_body>[\w\W]+)'

POOLADM_POOL = r'(?P<pool>pool[\w\W]+?)\n\n'

POOLADM_PSET = r'(?P<pset>^\tpset[\w\W]+?)\n\n(?P<cpus>(\t\tcpu\n(\t\t\t.+\n)+\n?)+)'

POOLADM_CPU = r'(?P<cpu>\t\tcpu\n(\t\t\t.+\n)+)'

POOLADM_ERROR = r'pooladm: couldn\'t open pools state file: Facility is not active|pooladm: not found'

XM = r'\+ /usr/sbin/xm info *\n(?P<xm>(.+\n)+)\+ set \+xv'

XENPM = r'\+ /usr/sbin/xenpm get-cpu-topology *\n(?P<xm>(.+\n)+)\+ set \+xv'

XM_VCPU_LIST = r'\+ /usr/sbin/xm vcpu-list *\n(?P<header>.+)\n(?P<body>(.+\n)+)\+ set \+xv'

OVS_AGENT = r'(?P<content>(^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \d+\] DEBUG .*(\n((^\s+.*\n)+)?))+)'

OVM_SERVER_POOL = (
    r'\+{1,2} /usr/sbin/ovs-agent-db dump_db -c server_pool ?\n'
    r"^{'auto_remaster': (?P<auto_remaster>.*),\n"
    r"\s+'pool_alias': '(?P<pool_alias>.*)',\n"
    r"\s+'pool_master_ip': '(?P<pool_master_ip>.*)',\n"
    r"\s+'pool_member_ip_list': \[(?P<pool_member_ip_list>.*((\n\s+.*)+)?)\],\n"
    r"\s+'pool_uuid': '(?P<pool_uuid>.*)'\}\n"
    r'(?P<ending>^\+{1,2})'
)

SERVER_POOL_SERVERS_EACH = (
    r"^({| )'(?P<host_name>.+)': {'node_number': (?P<node_number>\d+),\n"
    r"\s+'registered_ip': '(?P<registered_ip>.+)',\n"
    r"\s+'roles': set\(\[(?P<roles>.+)\]\)}(,|})"
)

ZONECFG = r'(?P<body>\+ /usr/sbin/zonecfg -z .+ info ?\n([\w\W]+)?\+) /usr/sbin/pooladm'

ZONECFG_EACH_SECTION = r'\+ /usr/sbin/zonecfg -z (?P<zonename>.+) info ?\n(?P<body>[\w\W]+?)\n(\n|\+)'

ZONECFG_NO_OUTPUT_SECTION = r'\+ /usr/sbin/zonecfg -z (?P<zonename>.+) info ?\n(\n|\+|.+: No such zone configured)'

ZONECFG_GENERAL = r'(?P<zonecfg_general>(^(?! {2,}|\t|([\w\d: /\[\]-]+\w+:\n\s+))[\w\d: /\[\]-]+\n?)+)'

ZONECFG_SECTION = r'^{section}:\n(?P<zonecfg_section>((\t|  +).+\n)+)'

MACHINFO_OS_INFO = r'OS info: *\n(?P<os_info>[\w\W]+?)\n(@|/var|\./)'

MACHINFO_REVISION = r'@\(#\) \$Revision: (?P<revision>.+)'

MACHINFO_PLATFORM_INFO = (
    r'Platform info:\n'
    r' +(Model:|model string =) +(?P<model>.+)\n'
    r' +(Machine ID number:|machine id number =) +(?P<machine_id_number>.+)\n'
    r' +(Machine serial number:|machine serial number =) +(?P<machine_serial_number>.+)'
)

MACHINFO_FIRMWARE_INFO = (
    r'Firmware info:\n'
    r' +Firmware revision(:| =) +(?P<firmware_revision>.+)\n'
    r' +FP SWA driver revision: +(?P<driver_revision>.+)\n'
    r' +(?P<ipmi>IPMI.+)\n'
    r' +(BMC firmware revision:|BMC version:) +(?P<bmv_revision>.+)'
)

MACHINFO_MEMORY = r'Memory(: | = )(?P<memory_in_mb>\d+) MB \((?P<memory_in_gb>\d+(\.\d+)?) GB\)'

MACHINFO_CPU_INFO_V1 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*'
    r'(?P<cores>\d+) cores?, '
    r'(?P<logical_processors>\d+) logical processors? per socket ?\n\s*'
    r'((?P<qpi_gt_per_s>\d+.\d+) GT/s QPI|(?P<bus_mt_per_s>\d+(.\d+)?) MT/s bus|(?P<bus_mhz>\d+(.\d+)?) MHz bus)?(, )?CPU version (?P<cpu_version>.+)\n'
    r'\s*Active processor count: ?\n\s*'
    r'(?P<active_processor_socket_count>\d+) sockets? ?\n\s*'
    r'(?P<active_processor_core_count>\d+) cores?(( \((?P<active_processor_cores_range>\d+ to \d+|\d+) per socket\) ?)?(\n\s*'
    r'(?P<active_processor_logical_count>\d+) logical processors?( \((?P<active_processor_logical_range>\d+ to \d+|\d+) per socket\))? ?\n\s*'
    r'LCPU attribute is (?P<active_processor_lcpu>.+))?)?\n\n'
)

MACHINFO_CPU_INFO_V2 = r'CPU info:\n(?P<cpu_group>(\s+)?Number of CPUs = \d+\n(.+\n)+)'

MACHINFO_CPU_INFO_V3 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*'
    r'(?P<bus_mt_per_s>\d+(.\d+)?) MT/s bus, CPU version (?P<cpu_version>.+)\n\s*'
    r'(?P<logical_processors>\d+) logical processors? \((?P<logical_processors_range>\d+) per socket\) ?\n'
)

MACHINFO_CPU_INFO_V4 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*'
    r'(?P<qpi_gt_per_s>\d+(.\d+)?) GT/s QPI, CPU version (?P<cpu_version>.+)\n\s*'
    r'((?P<logical_processors>\d+) logical processors? \((?P<logical_processors_range>\d+) per socket\) ?)?\n'
)

MACHINFO_CPU_INFO_V5 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*(?P<bus_mhz>\d+(.\d+)?) MHz bus, CPU version (?P<cpu_version>.+)\n\s*'
)

MACHINFO_CPU_INFO_V4 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*'
    r'(?P<qpi_gt_per_s>\d+(.\d+)?) GT/s QPI, CPU version (?P<cpu_version>.+)\n\s*'
    r'((?P<logical_processors>\d+) logical processor(s)? \((?P<logical_processors_range>\d+) per socket\) ?)?\n'
)

MACHINFO_CPU_INFO_V5 = (
    r'CPU info:\n\s*(?P<cpu>.+)\n\s*'  # prevent unwrap
    r'(?P<bus_mhz>\d+(.\d+)?) MHz bus, CPU version (?P<cpu_version>.+)\n\s*'
)

MACHINFO_CACHE_INFO = (
    r'Cache info( \(per core\))?: *\n'
    r' +L1 Instruction: +(?P<l1_instruction>.+)\n'
    r' +L1 Data: +(?P<l1_data>.+)\n'
    r'( +L2 Instruction: +(?P<l2_instruction>.+)\n)?'
    r'( +L2 Data: +(?P<l2_data>.+)\n)?'
    r'( +L2 Unified: +(?P<l2_unified>.+)\n)?'
    r' +L3 Unified: +(?P<l3_unified>.+)'
)

VPARSTATUS_ERROR = r'vparstatus: Error: (?P<error_message>.+)'

VPARSTATUS_W = r'The (current|local) virtual partition (name )?is (?P<vpar_name>.+).'

VPARSTATUS_TABLE = r'^\[{table_name}\]\n((.+\n)+)?(?P<header>(\s+)?{header})\n(?P<format>[= ]+)\n(?P<body>(.+\n)+)'

VPARSTATUS_TABLE_WITHOUT_NAME = r'^(?P<header>(\s+)?{header})\n(?P<format>[= ]+)\n(?P<body>(.+\n)+)'

ODA_IMPLEMENTATION_TYPE = r'Implementation type : \[(?P<body>.*)\]'

OAKCLI_SHOW_PROCESSOR = r'^(?P<header>\tNAME.*)\n\s+^(?P<body>\tCPU(.*\n?)+)'

OAKCLI_SHOW_CPUPOOL_EACH = r'(^\s+(?P<pool_name>[a-zA-Z-]+)\s+\[(?P<cpu_list>[^]]+)])+'

# For matching the ipconfig and hosts commands, depending on the OS
IPADDR = r'Operating System Name=(?P<os>.*)\n.*\n(System IP Address.*\n)+'

ZONENAME = r'ZONENAME=(?P<zonename>.+)'

VIRTINFO_GENERAL = r'(?P<content>\+ /usr/sbin/virtinfo -ap[\w\W]+?(set|/usr))'

VIRTINFO = r'\+ /usr/sbin/virtinfo -ap\s*\n(?P<body>VERSION[\w\W]+?)\n\+(\+)? (set|/usr)'

VIRTINFO_NON_GLOBAL_ZONES_ERROR = (
    r'\+ /usr/sbin/virtinfo -ap\s*\n(?P<body>virtinfo can only be run from the global zone)\n\+ (set|/usr)'
)

VIRTINFO_VM_NOT_SUPPORTED = r'\+ /usr/sbin/virtinfo -ap\s*\n(?P<body>Virtual machines are not supported)\n\+ (set|/usr)'

VIRTINFO_ERROR = r'\+ /usr/sbin/virtinfo -ap\s*\n(?P<body>usage: virtinfo [[-c[\w\W]+?)\n(set|/usr|/sbin)'

VIRTINFO_NO_CONTENT = r'\+ /usr/sbin/virtinfo -ap\s*\n(set|/usr|LDoms)'

VIRTINFO_VERSION = r'VERSION (?P<version>.+)'

VIRTINFO_PARAMETERS = r'{parameter}(?P<data>(\|[^|=]+?=[^|=]+?)+)\n'

LDM_LIST = r'\+ (/usr/sbin/)?ldm list ?\n(?P<content>[\w\W]+?)\n\+(\+)? (/usr)?'

LDM_LIST_MATCHER1 = r'(?P<header>NAME +STATE +FLAGS +CONS +VCPU +MEMORY +UTIL +UPTIME)\n(?P<body>[\w\W]+)'

LDM_LIST_MATCHER2 = r'(?P<header>NAME +STATE +FLAGS +CONS +VCPU +MEMORY +UTIL +NORM +UPTIME)\n(?P<body>[\w\W]+)'

LDM_V = r'(?P<body>Logical Domain(s)? Manager (.*\s)+)'

LDOM_MANAGER = r'Logical Domains Manager \(v (?P<ldom_manager_version>.*)\)\s+Hypervisor control protocol v (?P<hypervisor_version>\d+\.\d+)\s+Using Hypervisor MD v (?P<hypervisor_md_version>\d+\.\d+)'

SYSTEM_PROM = r'(?P<body>System PROM:(.*\s)+)'

SYSTEM_PROM_MATCH = r'^\s+{section}\s+(?P<match>(.*))'

LDM_V_ERROR = r'(?P<error>Failed to connect to logical domain manager: Connection refused)'

LDM_LIST_RESMGMT = r'(?P<body>\+ (/usr/sbin/)?ldm list -o resmgmt,core .*\n[\w\W]*?\n\+? ?/sbin/zonename)'

LDM_LIST_RESMGMT_EACH = (
    r'(?P<match> (/usr/sbin/)?ldm list -o resmgmt,core (?P<name_1>.+)\s+NAME\s+(?P<name_2>[a-zA-Z0-9-_]+)\s+CORE\s+(?P<core>(CID\s+CPUSET\s+^(.+\(.+\)\n)+|COUNT:\s+\d+?\s+))\n'
    r'CONSTRAINT\s+(?P<constraint>^((.+\n)+)?)\n)(\+|/sbin/zonename)'
)

LDM_LIST_RESMGMT_CORES = r'(CID\s+CPUSET\n(?P<cid_cpuset>(\s+\d+?\s+\(.+\))+)|COUNT:\s+(?P<count>\d+?))'

RESMGMT_CONSTRAINT_MATCH = r'{section}=(?P<match>.+)'

LDM_LIST_DEVICES = r'VERSION (?P<version>\d+\.\d+)(\s+VCPU\s+(?P<vcpu>(\|pid=\d+\|free=\d+\n)+))?'

LDM_LIST_DEVICES_ERROR = r'(?P<error>Authorization failed)'

LDM_LIST_CONNECTION_ERROR = r'(?P<error>Failed to connect to logical domain manager: Connection refused)'

ICOD_STAT_GENERIC_EACH = r'(?P<icod_stat_each>^Software version(.+\n)+)'

ICOD_STAT_SUBSECTIONS = r'(?P<subsection>{subsection}\n(?P<body>(.+\n)+\n))'

IOSCAN_TABLE = (
    r'(?P<header>^Class +I +H/W +Path +Driver +S/W +State +H/W +Type +Description( +)?)\n'
    r'=+\n'
    r'(?P<body>((.+)\n?)+)'
)

SETBOOT_INFORMATION = (
    r'Primary bootpath : (?P<primary_bootpath>.*)\n'
    r'HA Alternate bootpath : (?P<ha_alternative_bootpath>.*)\n'
    r'Alternate bootpath : (?P<alternative_bootpath>.*)\n\n'
    r'Autoboot is (?P<autoboot_status>(ON|OFF)).*(\n(?P<hyperthreading>Hyperthreading : (ON|OFF)((\n\s+: .*)+)?))?'
)

ICAPSTATUS_ERROR = r'(?P<error>ERROR:\s+{error_message})'

ICAPSTATUS_BODY = r'(?P<content>Software version:(.*\n)+)'

ICAPSTATUS_V1 = (
    r'Software version: +(?P<software_version>.*)\n'
    r'Complex Information\n-+\n(?P<complex_information>(.*\n)+) +\n(.*\n)+'
    r'nPartition Resource Summary\n-+\n(?P<npartition_resource_summary>(.*\n)+)\n'
    r'vPartition Resource Summary\n-+\n(?P<vpartition_resource_summary>(.*\n)+)# IA'
)

ICAPSTATUS_NPARTITION_RESOURCE_SUMMARY = (
    r'\s+Cores\s+Memory \(Gb\)\n'
    r'[- ]+\n'
    r'NPar +NPar +NPar +has +\n'
    r'ID +Name +State VPars\? IA\* Tot +AA +CR +IA +Tot +AA +CR +\n'
    r'[- ]+\n'
    r'(?P<body>(.*\n)+)'
)

ICAPSTATUS_VPARTITION_RESOURCE_SUMMARY = (
    r'\s+Cores\s+Memory \(Gb\)\n'
    r'[- ]+\n'
    r'NPar +VPar +VPar +VPar +\n'
    r'ID +ID +Name +State +AC +AA +CR +AM +AA +CR\n'
    r'[- ]+\n'
    r'(?P<body>(.*\n)+(?<!\n\n))'
)

ICAPSTATUS_V2 = (
    r'(?P<icapstatus>Software version(.*:\s+.*\n)+)\n'
    r'(Local Virtual Partition Status\n-+\n(?P<local_virtual_partition_status>(.*:\s+.*\n)+)\n)?'
    r'Local nPartition Status(?P<npartition_status_date>.*)\n-+\n(?P<local_npartition_status>(.*:\s+.*\n)+)\n'
    r'Instant Capacity Resource Summary\n-+\n(?P<instant_capacity>(.*:\s+.*\n)+)\n'
    r'Allocation of Instant Capacity Resources among the nPartitions\n-+\n(?P<icap_allocation>((?!^\n).*\n)+)'
)

INSTANT_CAPACITY_RESOURCE_ALLOCATION = (
    r'(?P<header> +Intended Actual\nnPar Total Active +Active =+Inactive=+ Runs\nID +Cores Cores +Cores +Cores +Memory +Cells iCAP +nPar Name)\n'
    r'(?P<format>[ =]+)\n'
    r'(?P<body>(.*\n)+)'
)

VIRSH_LIST_TABLE = r'(?P<header> +Id +Name +State)\n-+\n(?P<body>(.*\n)+)'

VIRSH_VIRTUAL_SECTIONS = (
    r'(?P<body>\+ /usr/bin/virsh --readonly vcpuinfo .+\n[\w\W]*?\n\+ set \+xv(?!\n.+\n.+virsh --readonly))'
)

VIRSH_VIRTUAL_SECTION_EACH = (
    r'(?P<virsh_virtual_each>\+ /usr/bin/virsh --readonly vcpuinfo (?P<virtual_name>.+) --pretty\n'
    r'(?P<cpu_sections>[\w\W]*?\n\n))\+'
)

# Windows

WINDOWS_SCRIPT_VERSION_NAME = r'(?P<name>(lms_)?cpuq.cmd) v.(?P<version>\d+(\.\d+)+)'

WINDOWS_DATE_TIME = (
    r'(Script Start Date:( [a-z.]+)? *\D*?(?P<date>(\d+[./ -]+(\d+|\w+)[./ -]+\d+|\d+\. \d+\. \d+\.|\d+. (\d+.|[a-zA-Z]+) \d+)\D*?) *\n'
    r'Script Start Time: *(?P<time>\d+[.:]\d+[.:]\d+))'
)

WINDOWS_BETTER_DATE = r'(System Information report written at: *(?P<better_date>.*))'

WINDOWS_DATE = rf'^#+ *\n{WINDOWS_DATE_TIME}?[\w\W]*?#+ *\n{WINDOWS_BETTER_DATE}?'

WIN32_COMPUTER_SYSTEM = r'^System *\n(?P<body>[\w\W]+?)\nProcessors'

WIN32_PROCESSOR = r'Processors\n(?P<content>((.*\n){3,5})+)IP Address'

WIN32_OPERATING_SYSTEM = r'(?P<content>#+ *\nOperating System\n(\s*.+\n)+Computer Name: .+\n)'

WIN32_OPERATING_SYSTEM_WITH_CAPTION = (
    r'Operating System\n'
    r'\s*Caption: *(?P<caption>.+)\n'
    r'\s*Version: *(?P<version>.+)\n'
    r'Computer Name: (?P<computer_name>.+)'
)

WIN32_OPERATING_SYSTEM_WITHOUT_CAPTION = (
    r'Operating System\n'  # prevent unwrap
    r'\s+Version: *(?P<version>.+)\n'
    r'Computer Name: (?P<computer_name>.+)'
)

WINDOWS_ENVIRONMENT_VARIABLES = r'\[Environment Variables\]\n\n(?P<body>(.*\n)*)\n\[Print Jobs\]'

WINDOWS_MSINFO32 = r'#+ *\n(?P<body>System Information report.*\n(.*\n)*Page File.*\n)#+'

WINDOWS_NETWORK_ADAPTER_CONFIGURATION = (
    r'(?P<dns_domain>DNS Domain: .+)?\n'
    r'System *\n'
    r'[\w\W]+?IP Address *\n'
    r'(?P<ip_addresses>(\s+IP Address: .+)+)'
)

WINDOWS_REGISTRY = r'#+ *\nWindows Registry Editor Version (?P<reg_version>.*)\n(?P<body>(.*\n)*)\n#+'

WINDOWS_PROCESSOR_GROUPS = (
    r' +CPU Name: (?P<cpu_name>.+)\n'
    r' +CPU Description: (?P<cpu_description>.+)\n'
    r' +CPU MaximumClockSpeed \[MHz\]: (?P<cpu_maxclockspeed>.+)[\w\W]+?CPU NumberOfCores: (?P<cpu_no_of_cores>.+)\n'
    r' +CPU NumberOfLogicalProcessors: (?P<cpu_no_of_logicalproc>.+)'
)

# REGEX Functions for the commands without priority

LPARCFG = r'(?P<command>/proc/ppc64/lparcfg)'

OAKCLI = r'(?P<command>/opt/oracle/oak/bin/oakcli)'

KSTAT = r'(?P<command>/dev/kstat)'

HP_SRP = r'(?P<command>/opt/hpsrp/bin/srp)'

LSDEV = r'(?P<command>/usr/sbin/lsdev)'

LSATTR = r'(?P<command>/usr/sbin/lsattr)'

SMTCTL = r'(?P<command>/usr/sbin/smtctl)'

# Used for transformations
OVS_AGENT_START_REGEX = r"\[(?P<date_time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<pid>\d+)\] DEBUG \(service:(?P<service>\d+)\) async call start: migrate_vm\('(?P<repository_id>[a-z0-9]+)', '(?P<vm_id>[a-z0-9]+)', '(?P<destination>[a-z0-9._]+)', (?P<live>True|False), (?P<ssl>True|False)\)"

OVS_AGENT_END_REGEX = r'\[(?P<date_time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<pid>\d+)\] DEBUG \(base:(?P<base>\d+)\) async call complete: func: migrate_vm pid: (?P<pid2>\d+) status: (?P<status>[0-9]+) output:(?P<output>\0|.*)'
