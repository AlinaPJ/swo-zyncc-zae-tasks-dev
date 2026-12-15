# %%
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.ovm_sparc_solaris import OvmSparcSolarisTechnology


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


class TestIsMicrosoftVariant(ZaeTestCase):
    def test_true_for_microsoft_variant_report(self):
        self.assertTrue(OvmSparcSolarisTechnology._is_microsoft_variant(FakeMicrosoftReport()))

    def test_false_for_standard_variant_report(self):
        self.assertFalse(OvmSparcSolarisTechnology._is_microsoft_variant(FakeStandardReport()))
