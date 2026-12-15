# %%
from taskrunner.test.utils import ZaeTestCase

from shared import report_formulas


class ReportFormulasTest(ZaeTestCase):
    def test_placeholders(self):
        """Expect to be able to format all formulas with only these keys."""
        for formula in report_formulas.Formula:
            with self.subTest(name=formula.name):
                formula.format(start_row=1, end_row=2, start='A1', end='A2')
