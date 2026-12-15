# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.oraproducts import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            *** OTHER ORACLE PRODUCTS ***



            GREPME>>,bashir,CRUSHER,2011-01-11_11:11:11,bashir,CRUSHER,DS9,DS9_SCHEMAS,0,count,
            select 'LCARS' as DS9_FROM_ from LCARS.INTERFACE where rownum=1
                                                     *
            ERROR at line 1:
            ORA-00942: table or view does not exist


            Script runtime:                          64 seconds
            END OF SCRIPT
            """,
        )

        self.assert_regex_match(
            regexes.PASSTHROUGH,
            content,
            {
                'content': content,
            },
        )
