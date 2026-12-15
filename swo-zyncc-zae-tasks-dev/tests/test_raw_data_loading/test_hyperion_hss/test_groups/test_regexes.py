# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.hyperion_hss.groups import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_group_regex(self):
        header = dedent(
            """\
            #group
            """,
        )
        content = dedent(
            """\
            id,provider,name,description,internal_id
            Bashir, Native Directory, Bashir, Medical Officers, native://nvid=123?GROUP
            Zimmerman, Native Directory, Zimmerman, Medical Officers, native://nvid=456?GROUP
            """,
        )

        self.assert_regex_match(
            regexes.GROUP_CONTENT,
            header + content,
            {
                'content': content,
            },
        )

    def test_group_children_regex(self):
        header_block = dedent(
            """\



            #group_children
            id,group_id,group_provider,user_id,user_provider
            """,
        )
        header = dedent(
            """\
            id,group_id,group_provider,user_id,user_provider
            """,
        )
        content = dedent(
            """\
            Bashir,,, Bashir, Native Directory



            #group_children
            id,group_id,group_provider,user_id,user_provider
            Zimmerman,,, Zimmerman, Native Directory
            """,
        )

        self.assert_regex_match(
            regexes.GROUP_CHILDREN_CONTENT,
            header_block + content,
            {
                'header_block': header_block,
                'header': header,
                'content': content,
            },
        )
