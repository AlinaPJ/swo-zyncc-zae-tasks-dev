# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.power_cli.hw_inventory_information import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_flexera_regex(self):
        content = dedent(
            """/
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            """,
        )

        self.assert_regex_match(
            regexes.FLEXERA_SECTION,
            content,
            {
                'content': content,
            },
        )

    def test_hw_glas_section_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            ### VMware PowerCLI 123
            """,
        )

        self.assert_regex_match(
            regexes.HW_GLAS_SECTION,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[:3]),
            },
        )

    def test_hw_section_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ---------------===---------------
            [Date & Time] (yyyy-MM-dd-HHmmss): 2022-12-05-105428
            ---------------===---------------
            [Power CLI Version]: @{Name=VMware.PowerCLI; Version=12.7.0.20091289}
            ---------------End---------------
            """,
        )

        self.assert_regex_match(
            regexes.HW_SECTION,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[:3]),
            },
        )

    def test_timestamp_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ---------------===---------------
            [Date & Time] (yyyy-MM-dd-HHmmss): 2022-12-05-105428
            ---------------===---------------
            [Power CLI Version]: @{Name=VMware.PowerCLI; Version=12.7.0.20091289}
            ---------------End---------------
            """,
        )

        self.assert_regex_match(
            regexes.TIMESTAMP,
            content,
            {
                'body': '2022-12-05-105428',
            },
        )

    def test_timestamp_glas_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            ### VMware PowerCLI 123
            """,
        )

        self.assert_regex_match(
            regexes.TIMESTAMP_GLAS,
            content,
            {
                'body': '01/02/2013 14:25:36',
            },
        )

    def test_timestamp_glas_regex_alternative(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 8/14/2021 12:35:21 PM
            ===============
            ### VMware PowerCLI 123
            """,
        )

        self.assert_regex_match(
            regexes.TIMESTAMP_GLAS,
            content,
            {
                'body': '8/14/2021 12:35:21 PM',
            },
        )

    def test_vmware_power_cli_version_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ---------------===---------------
            [Date & Time] (yyyy-MM-dd-HHmmss): 2022-12-05-105428
            ---------------===---------------
            [Power CLI Version]: @{Name=VMware.PowerCLI; Version=12.7.0.20091289}
            ---------------End---------------
            """,
        )

        self.assert_regex_match(
            regexes.VMWARE_POWER_CLI_VERSION,
            content,
            {
                'name': 'VMware.PowerCLI',
                'version': '12.7.0.20091289',
            },
        )

    def test_vmware_power_cli_version_glas_regex(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            ### VMware PowerCLI 123
            """,
        )

        self.assert_regex_match(
            regexes.VMWARE_POWER_CLI_VERSION_GLAS,
            content,
            {
                'content': 'VMware PowerCLI 123',
            },
        )

    def test_vmware_power_cli_version_glas_regex_alternative(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            ### Microsoft.PowerShell.Utility Storage VMware.DeployAutomation VMware.ImageBuilder
            """,
        )

        self.assert_regex_match(
            regexes.VMWARE_POWER_CLI_VERSION_GLAS,
            content,
            {
                'content': 'Microsoft.PowerShell.Utility Storage VMware.DeployAutomation VMware.ImageBuilder',
            },
        )

    def test_power_cli_version_regex_alternative(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            ### 12.3.0.17860403
            """,
        )

        self.assert_regex_match(
            regexes.POWER_CLI_VERSION,
            content,
            {
                'content': '12.3.0.17860403',
            },
        )

    def test_dash_separated_characters_regex_alternative(self):
        content = dedent(
            """\
            "VCenterServerName","VCenterVersion","HostName","IsStandAlone"
            "foo","bar","a;b;c","true",
            "Bla","b40","1;2;3","false",
            ===============
            ### TimeStamp: 01/02/2013 14:25:36
            ===============
            7E-7E-EA-DD-68-CF-C5-2E-CC-D8-77-03-B2-A8-A2-DD
            """,
        )

        self.assert_regex_match(
            regexes.DASH_SEPARATED_CHARACTERS,
            content,
            {
                'content': '7E-7E-EA-DD-68-CF-C5-2E-CC-D8-77-03-B2-A8-A2-DD',
            },
        )
