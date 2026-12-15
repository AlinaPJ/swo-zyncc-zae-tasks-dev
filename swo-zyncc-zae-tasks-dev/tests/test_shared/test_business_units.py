# %%
from types import SimpleNamespace

from taskrunner.test.utils import ZaeTestCase

from shared.business_units import get_business_unit_values, join_business_units


def make_tag(value, provided=True, key='business_unit'):
    return SimpleNamespace(key=key, value=value, provided=provided)


class BusinessUnitsTest(ZaeTestCase):
    def test_get_business_unit_values(self):
        with self.subTest('No tags'):
            self.assertEqual(get_business_unit_values([]), set())

        with self.subTest('Other keys are ignored'):
            self.assertEqual(get_business_unit_values([make_tag('prod', key='environment')]), set())

        with self.subTest('Multiple business units are all returned'):
            tags = [make_tag('b'), make_tag('a'), make_tag('a')]
            self.assertEqual(get_business_unit_values(tags), {'a', 'b'})

        with self.subTest('Provided tags win over non-provided tags'):
            tags = [make_tag('a', provided=True), make_tag('b', provided=False)]
            self.assertEqual(get_business_unit_values(tags), {'a'})

        with self.subTest('Non-provided tags are used when there are no provided tags'):
            tags = [make_tag('a', provided=False), make_tag('b', provided=False)]
            self.assertEqual(get_business_unit_values(tags), {'a', 'b'})

        with self.subTest('Non-provided tags are used when the tags are a generator'):
            tags = [make_tag('a', provided=False), make_tag('b', provided=False)]
            self.assertEqual(get_business_unit_values(tag for tag in tags), {'a', 'b'})

    def test_join_business_units(self):
        self.assertEqual(join_business_units(set()), '')
        self.assertEqual(join_business_units({'a'}), 'a')
        self.assertEqual(join_business_units({'c', 'a', 'b'}), 'a, b, c')
