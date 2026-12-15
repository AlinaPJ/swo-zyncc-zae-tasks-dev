# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.ebs.lst_usage_based import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_usage_based_query(self):
        content = dedent(
            """\
            ================Usage Based Query =====================================
            =======================Disclaimer======================================
            *** The Usage Based Query is a standard tool and is not customized
            to only have certain scripts for a specific review. Therefore, only
            script results that are relevant will be considered.

            *** Some version specific scripts will generate an error when ran in
            a different version of E-Business Suite. This does not affect the
            output and should be ignored.
            =======================================================================


            ==============
            ***E-Business Suite Version

            12.1.3


            ==============
            ***Instance name and Host name
            """,
        )

        self.assert_regex_match(
            regexes.USAGE_BASED_QUERY_LMS,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[1:]),
            },
        )

    def test_section(self):
        content = dedent(
            """\
            ==============
            ***Section with body and without elapsed

            SOMETHING,HERE,


            ========
            ***Section without body and without elapsed


            ====================
            ***Section with body and elapsed

            SOMETHING,HERE,
            Elapsed: 00:00:00.02


            =============
            ***Section with no body with elapsed
            Elapsed: 00:00:00.02


            =================
            ***Section with multiple lines in body with elapsed

            SOMETHING,HERE,
            SOMETHING,THERE,
            SOMETHING,EVERYWHERE,
            Elapsed: 00:00:00.02


            ===
            """,
        )

        section = 'Section with body and without elapsed'
        with self.subTest(section):
            self.assert_regex_match(
                regexes.SECTION_LMS.format(section=section),
                content,
                {
                    'body': 'SOMETHING,HERE,',
                    'elapsed': None,
                },
            )
        section = 'Section without body and without elapsed'
        with self.subTest(section):
            self.assert_regex_match(
                regexes.SECTION_LMS.format(section=section),
                content,
                {
                    'body': '',
                    'elapsed': None,
                },
            )
        section = 'Section with body and elapsed'
        with self.subTest(section):
            self.assert_regex_match(
                regexes.SECTION_LMS.format(section=section),
                content,
                {
                    'body': 'SOMETHING,HERE,',
                    'elapsed': 'Elapsed: 00:00:00.02',
                },
            )
        section = 'Section with no body with elapsed'
        with self.subTest(section):
            self.assert_regex_match(
                regexes.SECTION_LMS.format(section=section),
                content,
                {
                    'body': '',
                    'elapsed': 'Elapsed: 00:00:00.02',
                },
            )
        section = 'Section with multiple lines in body with elapsed'
        with self.subTest(section):
            self.assert_regex_match(
                regexes.SECTION_LMS.format(section=section),
                content,
                {
                    'body': 'SOMETHING,HERE,\nSOMETHING,THERE,\nSOMETHING,EVERYWHERE,',
                    'elapsed': 'Elapsed: 00:00:00.02',
                },
            )

    def test_ebs_application_server_line(self):
        content = dedent(
            """\
            NODE_NAME:BASHIR|HOST:bashir|DOMAIN:starfleet.net|WEBHOST:
            NODE_NAME:PICARD.starfleet.NET|HOST:|DOMAIN:|WEBHOST:
            NODE_NAME:CRUSHER|HOST:crusher|DOMAIN:starfleet.net|WEBHOST:CRUSHER.starfleet.net
            """,
        )

        self.assert_regex_multiple_matches(
            regexes.EBS_APPLICATION_SERVER_LINE,
            content,
            [
                {
                    'node_name': 'BASHIR',
                    'host': 'bashir',
                    'domain': 'starfleet.net',
                    'webhost': '',
                },
                {
                    'node_name': 'PICARD.starfleet.NET',
                    'host': '',
                    'domain': '',
                    'webhost': '',
                },
                {
                    'node_name': 'CRUSHER',
                    'host': 'crusher',
                    'domain': 'starfleet.net',
                    'webhost': 'CRUSHER.starfleet.net',
                },
            ],
        )

    def test_oracle8_vinstance_line(self):
        content1 = 'BASHIR                                          crusher1234'
        content2 = 'BASHIR crusher1234'
        content3 = 'BASHIR\t\tcrusher1234'
        content4 = 'BASHIR\ncrusher1234'

        expected_match = {
            'instance_name': 'BASHIR',
            'host_name': 'crusher1234',
        }

        self.assert_regex_match(
            regexes.ORACLE8_VINSTANCE_LINE,
            content1,
            expected_match,
        )
        self.assert_regex_match(
            regexes.ORACLE8_VINSTANCE_LINE,
            content2,
            expected_match,
        )
        self.assert_regex_match(
            regexes.ORACLE8_VINSTANCE_LINE,
            content3,
            expected_match,
        )
        self.assert_regex_does_not_match(
            regexes.ORACLE8_VINSTANCE_LINE,
            content4,
        )

    def test_datetrack_profile_option_check(self):
        content = dedent(
            """\
            PER_ENABLE_DTW4                                                     Y
            DATETRACK:ENABLED                                                                Y
            DATETRACK:ENABLED
            N
            PER_ENABLE_DTW4
            """,
        )

        self.assert_regex_multiple_matches(
            regexes.DATETRACK_PROFILE_OPTION_CHECK,
            content,
            [
                {
                    'profile_option_name': 'PER_ENABLE_DTW4',
                    'profile_option_value': 'Y',
                },
                {
                    'profile_option_name': 'DATETRACK:ENABLED',
                    'profile_option_value': 'Y',
                },
                {
                    'profile_option_name': 'DATETRACK:ENABLED',
                    'profile_option_value': 'N',
                },
            ],
        )

    def test_datetrack_legislation_installation_check(self):
        content = dedent(
            """\
            PER
            PER                                                GB
            PER                                                GB                                                I
            """,
        )

        self.assert_regex_multiple_matches(
            regexes.DATETRACK_LEGISLATION_INSTALLATION_CHECK,
            content,
            [
                {
                    'application_short_name': 'PER',
                    'legislation_code': None,
                    'status': None,
                },
                {
                    'application_short_name': 'PER',
                    'legislation_code': 'GB',
                    'status': None,
                },
                {
                    'application_short_name': 'PER',
                    'legislation_code': 'GB',
                    'status': 'I',
                },
            ],
        )
