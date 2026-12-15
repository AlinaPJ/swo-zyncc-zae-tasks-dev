# %%
import types

from functools import partial

from licensing.quantifiers import get_grouped_metrics


class CatalogTestMixin:
    """This mixin adds catalog testing methods which checks the validity of licensing catalogs."""

    maxDiff = None

    def assert_valid_scenarios(self, sections):
        valid_key_types = {
            'name': str,
            'key': str,
            'metric': types.FunctionType | partial,
        }

        for section in sections:
            # Check if only valid keys are used and that their values are the correct type
            for key, value in section.items():
                self.assertIsInstance(value, valid_key_types[key])

            # Sanity checks
            self.assertIn('name', section, 'Metrics should have a name')
            self.assertIn('key', section, 'Metrics should have a key')
            self.assertIn('metric', section, 'Metrics should have a metric function')

    def assert_valid_quantification_scenarios(self, sections):
        valid_key_types = {
            'name': str,
            'filters': dict,
            'quantifier': str,
        }

        for section in sections:
            # Check if only valid keys are used and that their values are the correct type
            for key, value in section.items():
                self.assertIsInstance(value, valid_key_types[key])

            # Sanity checks
            self.assertIn('name', section, 'Quantifications should have a name')
            self.assertIn('filters', section, 'Quantifications should have filters')
            self.assertIn('quantifier', section, 'Quantifications should have quantifier')
            self.assertIn(section['quantifier'], get_grouped_metrics(), 'Quantifier should be one of METRICS')
