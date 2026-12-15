# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.fnms_reports.apps_devices import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class GeneralRegexesTest(RegexTestMixin, ZaeTestCase):
    def test_passthrough_regex(self):
        content = dedent(
            """\
            "Application - Publisher","Application - Name","Application - Product","Application - Edition","Application - Version","Application - Classification","Inventory device - Inventory device name","Inventory device - Chassis type","Inventory device - Status","Inventory device - Category","Inventory device - Corporate structure","Inventory device - Location","Inventory device - Inventory device type","Inventory device - Domain name","Inventory device - Cost center","Inventory device - Manufacturer","Inventory device - Model","Inventory device - Role","Inventory device - Operating system","Inventory device - Processor type","Inventory device - Number of sockets","Inventory device - Processors","Inventory device - Cores (number)","Inventory device - Threads (number)"
            "","","","","","","","","","","","","","","","","","","","","","","",""
            """,
        )

        self.assert_regex_match(
            regexes.PASSTHROUGH,
            content,
            {
                'content': content,
            },
        )
