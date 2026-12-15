# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.cpu_queries.lms_cpuq import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class GeneralRegexesTest(RegexTestMixin, ZaeTestCase):
    def test_passthrough_regex(self):
        content = dedent(
            """\
            [BEGIN SCRIPT INFO]
            Script Name=/path/to/lms_cpuq.sh
            Script Version=15.1.0.0
            Script Command options=
            Script Command shell=
            Script Command user=
            Script Start Time=01/01/2001 11:11 CEST
            Script End Time=01/01/2001 11:11 CEST
            [END SCRIPT INFO]
            [BEGIN SYSTEM INFO]
            """,
        )

        self.assert_regex_match(
            regexes.PASSTHROUGH,
            content,
            {
                'content': content,
            },
        )


class UnixRegexesTest(RegexTestMixin, ZaeTestCase):
    def test_script_info_regex(self):
        content = dedent(
            """\
            [BEGIN SCRIPT INFO]
            Script Name=/path/to/lms_cpuq.sh
            Script Version=15.1.0.0
            Script Command options=
            Script Command shell=
            Script Command user=
            Script Start Time=01/01/2001 11:11 CEST
            Script End Time=01/01/2001 11:11 CEST
            [END SCRIPT INFO]
            [BEGIN SYSTEM INFO]
            """,
        )

        self.assert_regex_match(
            regexes.SCRIPT_INFO,
            content,
            {
                'content': '\n'.join(content.splitlines()[1:-1]),
            },
        )

    def test_system_info_section_regex(self):
        content = dedent(
            """\
            [BEGIN SYSTEM INFO]
            Machine Name=foo
            Operating System Name=BAR
            Operating System Release=1.1
            [END SYSTEM INFO]
            """,
        )

        self.assert_regex_match(
            regexes.SYSTEM_INFO,
            content,
            {
                'content': '\n'.join(content.splitlines()[1:]),
            },
        )

    def test_cpuinfo_section_regex(self):
        content = dedent(
            """\
            + cat /proc/cpuinfo
            processor	: 0
            vendor_id	: GenuineIntel
            cpu family	: 6
            model		: 85
            model name	: Intel(R) Xeon(R) Gold 6244 CPU @ 3.60GHz
            stepping	: 7
            microcode	: 0x5003003
            cpu MHz		: 3599.999
            cache size	: 25344 KB
            physical id	: 0
            siblings	: 1
            core id		: 0
            cpu cores	: 1
            apicid		: 0
            initial apicid	: 0
            fpu		: yes
            fpu_exception	: yes
            cpuid level	: 22
            wp		: yes
            flags		: fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss syscall nx pdpe1gb rdtscp lm constant_tsc arch_perfmon nopl xtopology tsc_reliable nonstop_tsc eagerfpu pni pclmulqdq ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt tsc_deadline_timer aes xsave avx f16c rdrand hypervisor lahf_lm abm 3dnowprefetch invpcid_single ssbd ibrs ibpb stibp ibrs_enhanced fsgsbase tsc_adjust bmi1 avx2 smep bmi2 invpcid avx512f avx512dq rdseed adx smap clflushopt clwb avx512cd avx512bw avx512vl xsaveopt xsavec arat pku ospke md_clear spec_ctrl intel_stibp flush_l1d arch_capabilities
            bogomips	: 7199.99
            clflush size	: 64
            cache_alignment	: 64
            address sizes	: 43 bits physical, 48 bits virtual
            power management:
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.STANDARD_SECTION.format(
                section=r'\+{1,2} cat /proc/cpuinfo',
                ending=r'^\+{1,2}',
            ),
            content,
            {
                'body': '\n'.join(content.splitlines()[1:-1]),
                'ending': '+',
            },
        )

    def test_cpuinfo_section_regex_alternate(self):
        content = dedent(
            """\
            + cat /proc/cpuinfo
            processor	: 0
            vendor_id	: GenuineIntel
            cpu family	: 6
            model		: 85
            model name	: Intel(R) Xeon(R) Gold 6244 CPU @ 3.60GHz
            stepping	: 7
            microcode	: 0x5003003
            cpu MHz		: 3599.999
            cache size	: 25344 KB
            physical id	: 0
            siblings	: 1
            core id		: 0
            cpu cores	: 1
            apicid		: 0
            initial apicid	: 0
            fpu		: yes
            fpu_exception	: yes
            cpuid level	: 22
            wp		: yes
            flags		: fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss syscall nx pdpe1gb rdtscp lm constant_tsc arch_perfmon nopl xtopology tsc_reliable nonstop_tsc eagerfpu pni pclmulqdq ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt tsc_deadline_timer aes xsave avx f16c rdrand hypervisor lahf_lm abm 3dnowprefetch invpcid_single ssbd ibrs ibpb stibp ibrs_enhanced fsgsbase tsc_adjust bmi1 avx2 smep bmi2 invpcid avx512f avx512dq rdseed adx smap clflushopt clwb avx512cd avx512bw avx512vl xsaveopt xsavec arat pku ospke md_clear spec_ctrl intel_stibp flush_l1d arch_capabilities
            bogomips	: 7199.99
            clflush size	: 64
            cache_alignment	: 64
            address sizes	: 43 bits physical, 48 bits virtual
            power management:
            + /usr/sbin/dmidecode --type processor
            """,
        )

        self.assert_regex_match(
            regexes.STANDARD_SECTION.format(
                section=r'\+{1,2} cat /proc/cpuinfo',
                ending=r'^\+{1,2}',
            ),
            content,
            {
                'body': '\n'.join(content.splitlines()[1:-1]),
                'ending': '+',
            },
        )

    def test_dmidecode_1_4_section_regex(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode --type processor
            # dmidecode 2.10
            SMBIOS 2.6 present.

            Handle 0x0400, DMI type 4, 42 bytes
            Processor Information
                Socket Designation: Proc 1
                Type: Central Processor
                Family: Xeon
                Manufacturer: Intel
                ID: A5 06 01 00 FF FB EB BF
                Signature: Type 0, Family 6, Model 26, Stepping 5
                Flags:
                    FPU (Floating-point unit on-chip)
                    VME (Virtual mode extension)
                    DE (Debugging extension)
                    PSE (Page size extension)
                    TSC (Time stamp counter)
                    MSR (Model specific registers)
                    PAE (Physical address extension)
                    MCE (Machine check exception)
                    CX8 (CMPXCHG8 instruction supported)
                    APIC (On-chip APIC hardware supported)
                    SEP (Fast system call)
                    MTRR (Memory type range registers)
                    PGE (Page global enable)
                    MCA (Machine check architecture)
                    CMOV (Conditional move instruction supported)
                    PAT (Page attribute table)
                    PSE-36 (36-bit page size extension)
                    CLFSH (CLFLUSH instruction supported)
                    DS (Debug store)
                    ACPI (ACPI supported)
                    MMX (MMX technology supported)
                    FXSR (Fast floating-point save and restore)
                    SSE (Streaming SIMD extensions)
                    SSE2 (Streaming SIMD extensions 2)
                    SS (Self-snoop)
                    HTT (Hyper-threading technology)
                    TM (Thermal monitor supported)
                    PBE (Pending break enabled)
                Version: Intel(R) Xeon(R) CPU X5550 @ 2.67GHz
                Voltage: 1.4 V
                External Clock: 133 MHz
                Max Speed: 4800 MHz
                Current Speed: 2667 MHz
                Status: Populated, Enabled
                Upgrade: Socket LGA1366
                L1 Cache Handle: 0x0710
                L2 Cache Handle: 0x0720
                L3 Cache Handle: 0x0730
                Serial Number: Not Specified
                Asset Tag: Not Specified
                Part Number: Not Specified
                Core Count: 4
                Core Enabled: 4
                Thread Count: 8
                Characteristics:
                    64-bit capable

            + /usr/sbin/dmidecode --type system
            + egrep -i 'system information|manufacturer|product'
            System Information
                Manufacturer: HP
                Product Name: ProLiant DL380 G6
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_SECTIONS,
            content,
            {
                'dmidecode_processor': '\n'.join(content.splitlines()[1:61]) + '\n',
                'dmidecode_system': '\n'.join(content.splitlines()[62:-1]) + '\n',
            },
        )

    def test_dmidecode_type_4_regex(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode --type processor
            # dmidecode 2.10
            SMBIOS 2.6 present.

            Handle 0x0400, DMI type 4, 42 bytes
            Processor Information
                Socket Designation: Proc 1
                Type: Central Processor
                Family: Xeon
                Manufacturer: Intel
                ID: A5 06 01 00 FF FB EB BF
                Signature: Type 0, Family 6, Model 26, Stepping 5
                Flags:
                    FPU (Floating-point unit on-chip)
                    VME (Virtual mode extension)
                    DE (Debugging extension)
                    PSE (Page size extension)
                    TSC (Time stamp counter)
                    MSR (Model specific registers)
                    PAE (Physical address extension)
                    MCE (Machine check exception)
                    CX8 (CMPXCHG8 instruction supported)
                    APIC (On-chip APIC hardware supported)
                    SEP (Fast system call)
                    MTRR (Memory type range registers)
                    PGE (Page global enable)
                    MCA (Machine check architecture)
                    CMOV (Conditional move instruction supported)
                    PAT (Page attribute table)
                    PSE-36 (36-bit page size extension)
                    CLFSH (CLFLUSH instruction supported)
                    DS (Debug store)
                    ACPI (ACPI supported)
                    MMX (MMX technology supported)
                    FXSR (Fast floating-point save and restore)
                    SSE (Streaming SIMD extensions)
                    SSE2 (Streaming SIMD extensions 2)
                    SS (Self-snoop)
                    HTT (Hyper-threading technology)
                    TM (Thermal monitor supported)
                    PBE (Pending break enabled)
                Version: Intel(R) Xeon(R) CPU X5550 @ 2.67GHz
                Voltage: 1.4 V
                External Clock: 133 MHz
                Max Speed: 4800 MHz
                Current Speed: 2667 MHz
                Status: Populated, Enabled
                Upgrade: Socket LGA1366
                L1 Cache Handle: 0x0710
                L2 Cache Handle: 0x0720
                L3 Cache Handle: 0x0730
                Serial Number: Not Specified
                Asset Tag: Not Specified
                Part Number: Not Specified
                Core Count: 4
                Core Enabled: 4
                Thread Count: 8
                Characteristics:
                    64-bit capable

            + /usr/sbin/dmidecode --type system
            + egrep -i 'system information|manufacturer|product'
            System Information
                Manufacturer: HP
                Product Name: ProLiant DL380 G6
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_TYPE4,
            content,
            {
                'dmidecode': content.split()[6],
                'smbios': content.split()[8],
                'body': '\n'.join(content.splitlines()[4:59]),
            },
        )

    def test_dmidecode_type_4_regex_extra_comments(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode --type processor
            # dmidecode 2.10

            # Heres some extra information
            # Where does it go
            # Is there any extra info occurring

            SMBIOS 2.6 present.

            Handle 0x0400, DMI type 4, 42 bytes
            Processor Information
                Socket Designation: Proc 1
                Type: Central Processor
                Family: Xeon
                Manufacturer: Intel
                ID: A5 06 01 00 FF FB EB BF
                Signature: Type 0, Family 6, Model 26, Stepping 5
                Flags:
                    FPU (Floating-point unit on-chip)
                    VME (Virtual mode extension)
                    DE (Debugging extension)
                    PSE (Page size extension)
                    TSC (Time stamp counter)
                    MSR (Model specific registers)
                    PAE (Physical address extension)
                    MCE (Machine check exception)
                    CX8 (CMPXCHG8 instruction supported)
                    APIC (On-chip APIC hardware supported)
                    SEP (Fast system call)
                    MTRR (Memory type range registers)
                    PGE (Page global enable)
                    MCA (Machine check architecture)
                    CMOV (Conditional move instruction supported)
                    PAT (Page attribute table)
                    PSE-36 (36-bit page size extension)
                    CLFSH (CLFLUSH instruction supported)
                    DS (Debug store)
                    ACPI (ACPI supported)
                    MMX (MMX technology supported)
                    FXSR (Fast floating-point save and restore)
                    SSE (Streaming SIMD extensions)
                    SSE2 (Streaming SIMD extensions 2)
                    SS (Self-snoop)
                    HTT (Hyper-threading technology)
                    TM (Thermal monitor supported)
                    PBE (Pending break enabled)
                Version: Intel(R) Xeon(R) CPU X5550 @ 2.67GHz
                Voltage: 1.4 V
                External Clock: 133 MHz
                Max Speed: 4800 MHz
                Current Speed: 2667 MHz
                Status: Populated, Enabled
                Upgrade: Socket LGA1366
                L1 Cache Handle: 0x0710
                L2 Cache Handle: 0x0720
                L3 Cache Handle: 0x0730
                Serial Number: Not Specified
                Asset Tag: Not Specified
                Part Number: Not Specified
                Core Count: 4
                Core Enabled: 4
                Thread Count: 8
                Characteristics:
                    64-bit capable

            + /usr/sbin/dmidecode --type system
            + egrep -i 'system information|manufacturer|product'
            System Information
                Manufacturer: HP
                Product Name: ProLiant DL380 G6
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_TYPE4,
            content,
            {
                'dmidecode': content.split()[6],
                'smbios': content.split()[25],
                'body': '\n'.join(content.splitlines()[9:64]),
            },
        )

    def test_dmidecode_type_4_regex_smbios_comments(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode --type processor
            # dmidecode 2.10

            # Heres some extra information
            # Where does it go
            # Is there any extra info occurring

            SMBIOS 2.6 present.
            # Heres some more comments
            # Some random data after SMBIOS
            # To make sure the regex works as intended

            Handle 0x0400, DMI type 4, 42 bytes
            Processor Information
                Socket Designation: Proc 1
                Type: Central Processor
                Family: Xeon
                Manufacturer: Intel
                ID: A5 06 01 00 FF FB EB BF
                Signature: Type 0, Family 6, Model 26, Stepping 5
                Flags:
                    FPU (Floating-point unit on-chip)
                    VME (Virtual mode extension)
                    DE (Debugging extension)
                    PSE (Page size extension)
                    TSC (Time stamp counter)
                    MSR (Model specific registers)
                    PAE (Physical address extension)
                    MCE (Machine check exception)
                    CX8 (CMPXCHG8 instruction supported)
                    APIC (On-chip APIC hardware supported)
                    SEP (Fast system call)
                    MTRR (Memory type range registers)
                    PGE (Page global enable)
                    MCA (Machine check architecture)
                    CMOV (Conditional move instruction supported)
                    PAT (Page attribute table)
                    PSE-36 (36-bit page size extension)
                    CLFSH (CLFLUSH instruction supported)
                    DS (Debug store)
                    ACPI (ACPI supported)
                    MMX (MMX technology supported)
                    FXSR (Fast floating-point save and restore)
                    SSE (Streaming SIMD extensions)
                    SSE2 (Streaming SIMD extensions 2)
                    SS (Self-snoop)
                    HTT (Hyper-threading technology)
                    TM (Thermal monitor supported)
                    PBE (Pending break enabled)
                Version: Intel(R) Xeon(R) CPU X5550 @ 2.67GHz
                Voltage: 1.4 V
                External Clock: 133 MHz
                Max Speed: 4800 MHz
                Current Speed: 2667 MHz
                Status: Populated, Enabled
                Upgrade: Socket LGA1366
                L1 Cache Handle: 0x0710
                L2 Cache Handle: 0x0720
                L3 Cache Handle: 0x0730
                Serial Number: Not Specified
                Asset Tag: Not Specified
                Part Number: Not Specified
                Core Count: 4
                Core Enabled: 4
                Thread Count: 8
                Characteristics:
                    64-bit capable

            + /usr/sbin/dmidecode --type system
            + egrep -i 'system information|manufacturer|product'
            System Information
                Manufacturer: HP
                Product Name: ProLiant DL380 G6
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_TYPE4,
            content,
            {
                'dmidecode': content.split()[6],
                'smbios': content.split()[25],
                'body': '\n'.join(content.splitlines()[12:67]),
            },
        )

    def test_dmidecode_1_4_section_regex_alternate(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode --type processor
            # dmidecode 2.10
            SMBIOS 2.6 present.

            Handle 0x0400, DMI type 4, 42 bytes
            Processor Information
                Socket Designation: Proc 1
                Type: Central Processor
                Family: Xeon
                Manufacturer: Intel
                ID: A5 06 01 00 FF FB EB BF
                Signature: Type 0, Family 6, Model 26, Stepping 5
                Flags:
                    FPU (Floating-point unit on-chip)
                    VME (Virtual mode extension)
                    DE (Debugging extension)
                    PSE (Page size extension)
                    TSC (Time stamp counter)
                    MSR (Model specific registers)
                    PAE (Physical address extension)
                    MCE (Machine check exception)
                    CX8 (CMPXCHG8 instruction supported)
                    APIC (On-chip APIC hardware supported)
                    SEP (Fast system call)
                    MTRR (Memory type range registers)
                    PGE (Page global enable)
                    MCA (Machine check architecture)
                    CMOV (Conditional move instruction supported)
                    PAT (Page attribute table)
                    PSE-36 (36-bit page size extension)
                    CLFSH (CLFLUSH instruction supported)
                    DS (Debug store)
                    ACPI (ACPI supported)
                    MMX (MMX technology supported)
                    FXSR (Fast floating-point save and restore)
                    SSE (Streaming SIMD extensions)
                    SSE2 (Streaming SIMD extensions 2)
                    SS (Self-snoop)
                    HTT (Hyper-threading technology)
                    TM (Thermal monitor supported)
                    PBE (Pending break enabled)
                Version: Intel(R) Xeon(R) CPU X5550 @ 2.67GHz
                Voltage: 1.4 V
                External Clock: 133 MHz
                Max Speed: 4800 MHz
                Current Speed: 2667 MHz
                Status: Populated, Enabled
                Upgrade: Socket LGA1366
                L1 Cache Handle: 0x0710
                L2 Cache Handle: 0x0720
                L3 Cache Handle: 0x0730
                Serial Number: Not Specified
                Asset Tag: Not Specified
                Part Number: Not Specified
                Core Count: 4
                Core Enabled: 4
                Thread Count: 8
                Characteristics:
                    64-bit capable

            + /usr/sbin/dmidecode --type system
            + egrep -i 'system information|manufacturer|product'
            System Information
                Manufacturer: HP
                Product Name: ProLiant DL380 G6
            4294967295 0
            [END SYSTEM INFO]
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_SECTIONS,
            content,
            {
                'dmidecode_processor': '\n'.join(content.splitlines()[1:61]) + '\n',
                'dmidecode_system': '\n'.join(content.splitlines()[62:-1]) + '\n',
            },
        )

    def test_dmidecode_full_table_regex(self):
        content = dedent(
            """\
            + /usr/sbin/dmidecode
            # dmidecode 2.2
            # SMBIOS entry point at 0x3ee7c000
            SMBIOS 2.3 present.
            20 structures occupying 1541 bytes.
            Table at 0x3EE7C020.
            Handle 0x0000
                DMI type 0, 18 bytes.
                BIOS Information
                    Vendor: HP
                    Version: 01.05
                    Release Date: 11/06/2006
                    Address: 0x00000
                    Runtime Size: 1024 kB
                    ROM Size: 8192 kB
                    Characteristics:
                        BIOS characteristics not supported
            Handle 0x0001
                DMI type 1, 25 bytes.
                System Information
                    Manufacturer: hp
                    Product Name: server rx2660
                    Version:
                    Serial Number: 0000000000
                    UUID: 00000000-0000-0000-0000-000000000000
                    Wake-up Type: Unknown
            Handle 0x0002
                DMI type 4, 40 bytes.
                Processor Information
                    Socket Designation: cpu socket 0
                    Type: Central Processor
                    Family: Itanium
                    Manufacturer: INTEL
                    ID: 00 00 00 00 00 00 00 00
                    Version: C2
                    Voltage:
                    External Clock: 266 MHz
                    Max Speed: 1600 MHz
                    Current Speed: 1594 MHz
                    Status: Populated, Enabled
                    Upgrade: ZIF Socket
                    L1 Cache Handle: Not Provided
                    L2 Cache Handle: Not Provided
                    L3 Cache Handle: Not Provided
                    Serial Number: 0000000000
                    Asset Tag: not defined
                    Part Number: 0000000
            Handle 0x0003
                DMI type 4, 40 bytes.
                Processor Information
                    Socket Designation: cpu socket 0
                    Type: Central Processor
                    Family: Itanium
                    Manufacturer: INTEL
                    ID: 00 00 00 01 00 00 00 00
                    Version:
                    Voltage:
                    External Clock: 266 MHz
                    Max Speed: 1600 MHz
                    Current Speed: 15524 MHz
                    Status: Populated, Disabled By User
                    Upgrade: ZIF Socket
                    L1 Cache Handle: Not Provided
                    L2 Cache Handle: Not Provided
                    L3 Cache Handle: Not Provided
                    Serial Number: 0000000000
                    Asset Tag: not defined
                    Part Number: 0000000
            Handle 0x000A
                DMI type 16, 15 bytes.
                Physical Memory Array
                    Location: System Board Or Motherboard
                    Use: System Memory
                    Error Correction Type: Multi-bit ECC
                    Maximum Capacity: 2048 GB
                    Error Information Handle: Not Provided
                    Number Of Devices: 8
            + set +xv
            """,
        )

        self.assert_regex_match(
            regexes.DMIDECODE_TYPE1_TYPE4_FULL_TABLE,
            content,
            {
                'dmidecode': '2.2',
                'smbios': '2.3',
                'dmidecode_system': '\n'.join(content.splitlines()[17:26]) + '\n',
                'dmidecode_processor': '\n'.join(content.splitlines()[26:68]) + '\n',
            },
        )

    def test_errpt_section_regex(self):
        content = dedent(
            """\
            + /usr/bin/errpt -a -J CLIENT_PMIG_STARTED,CLIENT_PMIG_DONE
            ---------------------------------------------------------------------------
            LABEL:          CLIENT_PMIG_DONE
            IDENTIFIER:     NCC1701A

            Date/Time:       Tue Dec  1 11:11:11 EST 2021
            Sequence Number: 74205
            Machine Id:      NCC74205
            Node Id:         bashir
            Class:           S
            Type:            INFO
            WPAR:            Global
            Resource Name:   pmig

            Description
            Client Partition Migration Completed

            ---------------------------------------------------------------------------
            LABEL:          CLIENT_PMIG_STARTED
            IDENTIFIER:     NCC1701B

            Date/Time:       Tue Dec  1 11:11:11 EST 2021
            Sequence Number: 74656
            Machine Id:      NCC74656
            Node Id:         crusher
            Class:           S
            Type:            INFO
            WPAR:            Global
            Resource Name:   pmig

            Description
            Client Partition Migration Started

            + /usr/bin/ls -l /tmp/oramsgfile.1701
            """,
        )

        matched_content = ''.join(content.splitlines(keepends=True)[1:-1])
        self.assert_regex_match(
            regexes.ERRPT,
            content,
            {
                'content': matched_content,
            },
        )

        # This tests the first occurrence of the pattern in the matched content
        self.assert_regex_match(
            regexes.ERRPT_PMIG_EACH,
            matched_content,
            {
                'label': 'CLIENT_PMIG_DONE',
                'identifier': 'NCC1701A',
                'date_time': 'Tue Dec  1 11:11:11 EST 2021',
                'sequence_number': '74205',
                'machine_id': 'NCC74205',
                'node_id': 'bashir',
                'class_type': 'S',
                'type': 'INFO',
                'wpar': 'Global',
                'resource_name': 'pmig',
                'description': 'Client Partition Migration Completed',
            },
        )

    def test_prtconf_section_regex(self):
        content = dedent(
            """\
            Operating System Name=AIX
            Operating System Release=5.3
            System IP Address 1=111.11.11.111
            + uname -Mm
            00F78BC94C00 IBM,8205-E6B
            + /usr/sbin/lsdev -Cc processor
            proc0 Available 00-00 Processor
            proc2 Defined   00-02 Processor
            + /usr/sbin/prtconf
            System Model: IBM,9009-22A
            Machine Serial Number: 1234567
            Processor Type: PowerPC_POWER9
            Processor Implementation Mode: POWER 7
            Processor Version: PV_7_Compat
            Number Of Processors: 2
            + /usr/bin/lparstat -iW
            """,
        )

        self.assert_regex_match(
            regexes.PRTCONF_SECTION,
            content,
            {
                'body': ''.join(content.splitlines(keepends=True)[9:-1]),
            },
        )

    def test_prtconf_section_regex_alternate(self):
        content = dedent(
            """\
            Operating System Name=AIX
            Operating System Release=5.3
            System IP Address 1=111.11.11.111
            ++ uname -Mm
            00F78BC94C00 IBM,8205-E6B
            ++ /usr/sbin/lsdev -Cc processor
            proc0 Available 00-00 Processor
            proc2 Defined   00-02 Processor
            ++ /usr/sbin/prtconf
            System Model: IBM,9009-22A
            Machine Serial Number: 1234567
            Processor Type: PowerPC_POWER9
            Processor Implementation Mode: POWER 7
            Processor Version: PV_7_Compat
            Number Of Processors: 2
            ++ /usr/bin/lparstat -iW
            """,
        )

        self.assert_regex_match(
            regexes.PRTCONF_SECTION,
            content,
            {
                'body': ''.join(content.replace('++', '+').splitlines(keepends=True)[9:-1]),
            },
        )

    def test_zonecfg_section_regex(self):
        content = dedent(
            """\
            Zone global configuration:
            + /usr/sbin/zonecfg -z global info
            file-mac-profile:
            pool:
            fs-allowed:
            + echo_print '\\nZone non_global_zone configuration:'
            + eval 'printf "%b\\n" "$*"'
            printf "%b\\n" "$*"+ /bin/printf '%b\\n' '\\nZone non_global_zone configuration:'

            Zone non_global_zone configuration:
            + /usr/sbin/zonecfg -z non_global_zone info
            zonename: non_global_zone
            zonepath: /zones/non_global_zone
            brand: solaris10
            autoboot: false
            autoshutdown: shutdown
            bootargs:
            pool:
            limitpriv:
            scheduling-class: FSS
            ip-type: shared
            hostid:
            fs-allowed:
            fs:
                dir: /export/home/oradata
                special: non_global_zone/oradata
                raw not specified
                type: zfs
                options: []
            fs:
                dir: /SWIFT_1116
                special: non_global_zone/SWIFT_1116
                raw not specified
                type: zfs
                options: []
            net:
                address: 10.101.01.01/01
                allowed-address not specified
                configure-allowed-address: true
                physical: physical
                defrouter not specified
            + /usr/sbin/pooladm
            """,
        )

        self.assert_regex_match(
            regexes.ZONECFG,
            content,
            {
                'body': '\n'.join(content.splitlines()[1:-1]) + '\n+',
            },
        )

    def test_zonecfg_each_section_regex(self):
        content = dedent(
            """\
            + /usr/sbin/zonecfg -z non_global_zone info
            zonecfg can only be run from the global zone.
            + /usr/sbin/pooladm
            """,
        )

        self.assert_regex_match(
            regexes.ZONECFG_EACH_SECTION,
            content,
            {
                'zonename': 'non_global_zone',
                'body': content.splitlines()[1],
            },
        )

    def test_zonecfg_no_output_section_regex(self):
        content = dedent(
            """\
            Zone global configuration:
            + /usr/sbin/zonecfg -z global info
            + /usr/sbin/pooladm
            """,
        )

        self.assert_regex_match(
            regexes.ZONECFG_NO_OUTPUT_SECTION,
            content,
            {
                'zonename': 'global',
            },
        )

    def test_ioscan_table_regex(self):
        content = dedent(
            """\
            Class       I  H/W Path  Driver    S/W State   H/W Type     Description
            ========================================================================
            processor   0  0/120     processor   CLAIMED     PROCESSOR    Processor
            processor   1  0/122     processor   CLAIMED     PROCESSOR    Processor
            processor   2  0/124     processor   CLAIMED     PROCESSOR    Processor
            processor   3  0/126     processor   CLAIMED     PROCESSOR    Processor
            processor   4  0/128     processor   CLAIMED     PROCESSOR    Processor
            processor   5  0/130     processor   CLAIMED     PROCESSOR    Processor
            processor   6  0/132     processor   CLAIMED     PROCESSOR    Processor
            processor   7  0/134     processor   CLAIMED     PROCESSOR    Processor
            processor   8  1/120     processor   CLAIMED     PROCESSOR    Processor
            processor   9  1/122     processor   CLAIMED     PROCESSOR    Processor
            processor  10  1/124     processor   CLAIMED     PROCESSOR    Processor
            processor  11  1/126     processor   CLAIMED     PROCESSOR    Processor
            processor  12  1/128     processor   CLAIMED     PROCESSOR    Processor
            processor  13  1/130     processor   CLAIMED     PROCESSOR    Processor
            processor  14  1/132     processor   CLAIMED     PROCESSOR    Processor
            processor  15  1/134     processor   CLAIMED     PROCESSOR    Processor
            """,
        )

        self.assert_regex_match(
            regexes.IOSCAN_TABLE,
            content,
            {
                'header': 'Class       I  H/W Path  Driver    S/W State   H/W Type     Description',
                'body': '\n'.join(content.splitlines()[2:]) + '\n',
            },
        )

    def test_machinfo_memory_regex_v1(self):
        content = dedent(
            """\
            Memory: 18427 MB (18 GB)

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_MEMORY,
            content,
            {
                'memory_in_mb': '18427',
                'memory_in_gb': '18',
            },
        )

    def test_machinfo_memory_regex_v2(self):
        content = dedent(
            """\
            Memory: 98273 MB (95.97 GB)

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_MEMORY,
            content,
            {
                'memory_in_mb': '98273',
                'memory_in_gb': '95.97',
            },
        )

    def test_machinfo_memory_regex_v3(self):
        content = dedent(
            """\
            Memory = 65550 MB (64.013672 GB)

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_MEMORY,
            content,
            {
                'memory_in_mb': '65550',
                'memory_in_gb': '64.013672',
            },
        )

    def test_machinfo_os_info_regex_v1(self):
        content = dedent(
            """\
            OS info:
               sysname  = HP-UX
               nodename = btens
               release  = B.11.23
               version  = U (unlimited-user license)
               machine  = ia64
               idnumber = 0708504635
               vmunix _release_version:
            @(#) $Revision: vmunix:    B11.23_LR FLAVOR=perf Fri Aug 29 22:35:38 PDT 2003 $
            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_OS_INFO,
            content,
            {
                'os_info': '\n'.join(content.splitlines()[1:-1]),
            },
        )

    def test_machinfo_os_info_regex_v2(self):
        content = dedent(
            """\
            OS info:
               Nodename:  ahxa1004
               Release:   HP-UX B.11.31
               Version:   U (unlimited-user license)
               Machine:   ia64
               ID Number: 0604174472
               vmunix adb: error: /stand/current/vmunix: No such file or directory.
            /var/tmp/mgsscript4149[293]: hpvmstatus:  not found.
            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_OS_INFO,
            content,
            {
                'os_info': '\n'.join(content.splitlines()[1:-1]),
            },
        )

    def test_machinfo_cpu_info_v1_regex_v1(self):
        content = dedent(
            """\
            CPU info:
               Intel(R)  Itanium(R)  Processor 9320 (1.33 GHz, 16 MB)
               4 cores, 8 logical processors per socket
               4.79 GT/s QPI, CPU version E0
                      Active processor count:
                      2 sockets
                      8 cores (4 per socket)
                      8 logical processors (4 per socket)
                      LCPU attribute is disabled

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V1,
            content,
            {
                'active_processor_core_count': '8',
                'active_processor_cores_range': '4',
                'active_processor_lcpu': 'disabled',
                'active_processor_logical_count': '8',
                'active_processor_logical_range': '4',
                'active_processor_socket_count': '2',
                'bus_mhz': None,
                'bus_mt_per_s': None,
                'cores': '4',
                'cpu': 'Intel(R)  Itanium(R)  Processor 9320 (1.33 GHz, 16 MB)',
                'cpu_version': 'E0',
                'logical_processors': '8',
                'qpi_gt_per_s': '4.79',
            },
        )

    def test_machinfo_cpu_info_v1_regex_v2(self):
        content = dedent(
            """\
            CPU info:
               Intel(R)  Itanium(R)  Processor 9350 (1.73 GHz, 6 MB)
               4 cores, 8 logical processors per socket
               4.79 GT/s QPI, CPU version E0
                      Active processor count:
                      1 socket
                      1 core
                      2 logical processors (2 per socket)
                      LCPU attribute is enabled

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V1,
            content,
            {
                'active_processor_core_count': '1',
                'active_processor_cores_range': None,
                'active_processor_lcpu': 'enabled',
                'active_processor_logical_count': '2',
                'active_processor_logical_range': '2',
                'active_processor_socket_count': '1',
                'bus_mhz': None,
                'bus_mt_per_s': None,
                'cores': '4',
                'cpu': 'Intel(R)  Itanium(R)  Processor 9350 (1.73 GHz, 6 MB)',
                'cpu_version': 'E0',
                'logical_processors': '8',
                'qpi_gt_per_s': '4.79',
            },
        )

    def test_machinfo_cpu_info_v1_regex_v3(self):
        content = dedent(
            """\
            CPU info:
               Intel(R) Itanium 2 9100 series processor (1.59 GHz, 9 MB)
               1 core, 1 logical processor per socket
               266 MHz bus, CPU version A1
                      Active processor count:
                      4 sockets
                      4 cores

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V1,
            content,
            {
                'active_processor_core_count': '4',
                'active_processor_cores_range': None,
                'active_processor_lcpu': None,
                'active_processor_logical_count': None,
                'active_processor_logical_range': None,
                'active_processor_socket_count': '4',
                'bus_mhz': '266',
                'bus_mt_per_s': None,
                'cores': '1',
                'cpu': 'Intel(R) Itanium 2 9100 series processor (1.59 GHz, 9 MB)',
                'cpu_version': 'A1',
                'logical_processors': '1',
                'qpi_gt_per_s': None,
            },
        )

    def test_machinfo_cpu_info_v1_regex_v4(self):
        content = dedent(
            """\
            CPU info:
               Intel(R)  Itanium(R)  Processor 9560 (2.53 GHz, 32 MB)
               8 cores, 16 logical processors per socket
               6.38 GT/s QPI, CPU version D0
                      Active processor count:
                      2 sockets
                      12 cores (5 to 7 per socket)
                      12 logical processors
                      LCPU attribute is disabled

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V1,
            content,
            {
                'active_processor_core_count': '12',
                'active_processor_cores_range': '5 to 7',
                'active_processor_lcpu': 'disabled',
                'active_processor_logical_count': '12',
                'active_processor_logical_range': None,
                'active_processor_socket_count': '2',
                'bus_mhz': None,
                'bus_mt_per_s': None,
                'cores': '8',
                'cpu': 'Intel(R)  Itanium(R)  Processor 9560 (2.53 GHz, 32 MB)',
                'cpu_version': 'D0',
                'logical_processors': '16',
                'qpi_gt_per_s': '6.38',
            },
        )

    def test_machinfo_cpu_info_v2_regex(self):
        content = dedent(
            """\
            CPU info:
               Number of CPUs = 8
               Number of enabled CPUs = 8
               Number of enabled sockets = 4
               Cores per socket = 2
               Clock speed = 1598 MHz
               Bus speed   = 533 MT/s
               CPUID registers
                  vendor information =       "GenuineIntel"
                  processor serial number =  0x0000000000000000
                  processor version info =   0x0000000020000704
                     architecture revision:       0
                     processor family:           32   Intel(R) Itanium 2 9000 series
                     processor model:             0   Intel(R) Itanium 2 9000 series
               Bus features
                  implemented =  0xbdf0000020000000
                  selected    =  0x0020000000000000
                     Exclusive Bus Cache Line Replacement Enabled
                     processor revision:          7   Stepping C2
                     largest CPUID reg:           4
                  processor capabilities =   0x0000000000000005
                                  implements long branch:  1
                    implements 16-byte atomic operations:  1

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V2,
            content,
            {
                'cpu_group': ''.join(content.splitlines(keepends=True)[1:-1]),
            },
        )

    def test_machinfo_cpu_info_v3_regex(self):
        content = dedent(
            """\
            CPU info:
              2 Intel(R) Itanium 2 9100 series processors (1.67 GHz, 18 MB)
                      666 MT/s bus, CPU version A1
                      4 logical processors (2 per socket)

            """,
        )

        self.assert_regex_match(
            regexes.MACHINFO_CPU_INFO_V3,
            content,
            {
                'cpu': '2 Intel(R) Itanium 2 9100 series processors (1.67 GHz, 18 MB)',
                'bus_mt_per_s': '666',
                'cpu_version': 'A1',
                'logical_processors': '4',
                'logical_processors_range': '2',
            },
        )


class WindowsRegexesTest(RegexTestMixin, ZaeTestCase):
    def test_windows_section_regex(self):
        content = dedent(
            """\
            lms_cpuq.cmd v.16.2.1
            ################################
            Script Start Date: Thu 01/01/2001
            Script Start Time: 11:11:11.11
            ################################
            System Information report written at: 01/01/2001 11:11:11
            """,
        )

        self.assert_regex_match(
            regexes.WINDOWS_SCRIPT_VERSION_NAME,
            content,
            {
                'name': 'lms_cpuq.cmd',
                'version': '16.2.1',
            },
        )

    def test_win32_system_regex(self):
        content = dedent(
            """\
            System
              Manufacturer: FOO
              Model: BAR X3
              NumberOfProcessors: 2
            Processors
              CPU Name: Intel(R) Xeon(R) CPU           E5606  @ 2.13GHz

            """,
        )

        self.assert_regex_match(
            regexes.WIN32_COMPUTER_SYSTEM,
            content,
            {
                'body': '\n'.join(content.splitlines()[1:4]),
            },
        )

    def test_win32_processor_regex(self):
        content = dedent(
            """\
            Processors
              CPU Name: Intel(R) Xeon(R) CPU           E5606  @ 2.13GHz
              CPU Description: EM64T Family 6 Model 44 Stepping 2
              CPU MaximumClockSpeed [MHz]: 2133
              CPU Name: Intel(R) Xeon(R) CPU           E5606  @ 2.13GHz
              CPU Description: EM64T Family 6 Model 44 Stepping 2
              CPU MaximumClockSpeed [MHz]: 2133
              CPU NumberOfCores: PATCH NOT AVAILABLE
              CPU NumberOfLogicalProcessors: PATCH NOT AVAILABLE
            IP Address
              IP Address: 128.0.0.1
            """,
        )

        self.assert_regex_match(
            regexes.WIN32_PROCESSOR,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[1:9]),
            },
        )

    def test_win32_operating_system_with_caption_regex(self):
        content = dedent(
            """\
            ################################
            Operating System
              Caption: Microsoft(R) Windows(R) Server 2003, Standard Edition
              Version: 5.2.3790
            Computer Name: DCOCDQ
            System
              Manufacturer: Dell Inc.
            """,
        )

        self.assert_regex_match(
            regexes.WIN32_OPERATING_SYSTEM_WITH_CAPTION,
            content,
            {
                'caption': 'Microsoft(R) Windows(R) Server 2003, Standard Edition',
                'computer_name': 'DCOCDQ',
                'version': '5.2.3790',
            },
        )

    def test_win32_operating_system_without_caption_regex(self):
        content = dedent(
            """\
            ################################
            Operating System
              Version: 5.2.3790
            Computer Name: DCOCDQ
            System
              Manufacturer: Dell Inc.
            """,
        )

        self.assert_regex_match(
            regexes.WIN32_OPERATING_SYSTEM_WITHOUT_CAPTION,
            content,
            {
                'computer_name': 'DCOCDQ',
                'version': '5.2.3790',
            },
        )

    def test_windows_environment_variables_regex(self):
        content = dedent(
            """\
            [Environment Variables]

            Variable	Value	User Name
            ComSpec	%SystemRoot%\\system32\\cmd.exe	<SYSTEM>
            FP_NO_HOST_CHECK	NO	<SYSTEM>
            OS	Windows_NT	<SYSTEM>
            PROCESSOR_ARCHITECTURE	AMD64	<SYSTEM>
            TEMP	%SystemRoot%\\TEMP	<SYSTEM>
            TMP	%SystemRoot%\\TEMP	<SYSTEM>

            [Print Jobs]

            """,
        )

        self.assert_regex_match(
            regexes.WINDOWS_ENVIRONMENT_VARIABLES,
            content,
            {
                'body': ''.join(content.splitlines(keepends=True)[2:9]),
            },
        )

    def test_windows_msinfo32_regex(self):
        content = dedent(
            """\
            ################################
            System Information report written at: 11/17/17 11:30:48
            System Name: FOO
            [System Summary]

            Item	Value
            OS Name	Microsoft(R) Windows(R) Server 2003, Enterprise Edition
            Version	1.1
            Other OS Description 	R2
            OS Manufacturer	Microsoft Corporation
            Page File Space	1.00 GB
            Page File	C:\\pagefile.sys
            ################################
            regedit
            """,
        )

        self.assert_regex_match(
            regexes.WINDOWS_MSINFO32,
            content,
            {
                'body': ''.join(content.splitlines(keepends=True)[1:12]),
            },
        )

    def test_windows_network_adapter_configuration_regex(self):
        content = dedent(
            """\
            Computer Name: FOO
            DNS Domain: bar.example.com
            System
              CPU NumberOfLogicalProcessors: PATCH NOT AVAILABLE
            IP Address
              IP Address: 127.0.0.1
              IP Address: 127.0.0.1
            Script End Time: 11:11:11.11
            """,
        )

        self.assert_regex_match(
            regexes.WINDOWS_NETWORK_ADAPTER_CONFIGURATION,
            content,
            {
                'dns_domain': 'DNS Domain: bar.example.com',
                'ip_addresses': '\n'.join(content.splitlines()[5:7]),
            },
        )

    def test_windows_registry_regex(self):
        content = dedent(
            """\
            ################################
            Windows Registry Editor Version 5.00

            [HKEY_LOCAL_MACHINE\\Hardware\\Description\\System\\CentralProcessor]

            [HKEY_LOCAL_MACHINE\\Hardware\\Description\\System\\CentralProcessor\\0]
            "Component Information"=hex:00,00,00,00,00,00,00,00,00,00,00,00,00,00,00,00
            "Identifier"="Intel64 Family 6 Model 44 Stepping 2"
            "Configuration Data"=hex(9):ff,ff,ff,ff,ff,ff,ff,ff,00,00,00,00,00,00,00,00
            "ProcessorNameString"="Intel(R) Xeon(R) CPU           X5650  @ 2.67GHz"
            "VendorIdentifier"="GenuineIntel"

            ################################
            Preparing to run VB Script file
            """,
        )

        self.assert_regex_match(
            regexes.WINDOWS_REGISTRY,
            content,
            {
                'reg_version': '5.00',
                'body': ''.join(content.splitlines(keepends=True)[2:11]),
            },
        )
