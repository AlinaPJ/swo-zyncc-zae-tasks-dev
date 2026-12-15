# %%
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.ovm_x86 import OvmX86Technology


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


class TestIsMicrosoftVariant(ZaeTestCase):
    def test_true_for_microsoft_variant_report(self):
        self.assertTrue(OvmX86Technology._is_microsoft_variant(FakeMicrosoftReport()))

    def test_false_for_standard_variant_report(self):
        self.assertFalse(OvmX86Technology._is_microsoft_variant(FakeStandardReport()))
