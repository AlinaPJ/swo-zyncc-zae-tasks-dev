# %%
import re

from taskrunner.test.utils import ZaeTestCase

from licensing.reports import entitlements_licenses_product_name_mapping as mapping


class TestEntitlementsLicensesProductNameMapping(ZaeTestCase):
    def test_normalize_handles_none_whitespace_and_case(self) -> None:
        self.assertEqual(mapping.normalize(None), '')
        self.assertEqual(mapping.normalize(''), '')
        self.assertEqual(mapping.normalize('  Oracle Database  '), 'oracle database')

    def test_normalize_for_matching_strips_vendor_suffix(self) -> None:
        self.assertEqual(
            mapping.normalize_for_matching('Cloud Management Pack for Oracle Database'),
            'cloud management pack',
        )
        self.assertEqual(
            mapping.normalize_for_matching('Java Desktop System for Sun Microsystems'),
            'java desktop system',
        )

    def test_normalize_for_matching_strips_edition_qualifiers(self) -> None:
        self.assertEqual(mapping.normalize_for_matching('WebLogic Server Enterprise Edition'), 'weblogic server')
        self.assertEqual(mapping.normalize_for_matching('Oracle Database Standard Edition'), 'oracle database')
        self.assertEqual(mapping.normalize_for_matching('My Product High Availability'), 'my product')

    def test_product_mapping_has_one_row_per_entitlement(self) -> None:
        self.assertEqual(len(mapping.PRODUCT_MAPPING), len(mapping.ENTITLEMENTS))

    def test_product_mapping_rows_have_expected_keys(self) -> None:
        expected_keys = {
            'sco_product_type',
            'sco_product_group',
            'sco_product_category',
            'sco_product_name',
            'rl_product_type',
            'rl_product_category_group',
            'rl_product_sub_category',
            'rl_product_name',
            'rl_product_edition',
        }

        for row in mapping.PRODUCT_MAPPING:
            with self.subTest(sco_product_type=row.get('sco_product_type')):
                self.assertEqual(set(row.keys()), expected_keys)

    def test_product_mapping_has_unique_sco_product_types(self) -> None:
        sco_product_types = [row['sco_product_type'] for row in mapping.PRODUCT_MAPPING]
        self.assertEqual(len(set(sco_product_types)), len(sco_product_types))

    def test_products_rows_have_na_edition(self) -> None:
        for row in mapping.PRODUCTS:
            with self.subTest(rl_product_type=row['rl_product_type']):
                self.assertEqual(row['rl_product_edition'], 'n/a')

    def test_database_edition_license_rows_strip_database_and_edition_words(self) -> None:
        database_license_types = {f'License.{member.name}' for member in mapping.DATABASE_EDITION_PRODUCTS}

        for row in mapping.LICENSES:
            if row['rl_product_type'] not in database_license_types:
                continue

            edition = row['rl_product_edition']
            with self.subTest(rl_product_type=row['rl_product_type'], rl_product_edition=edition):
                if edition and edition != 'n/a':
                    self.assertIsNone(re.search(r'\b(database|edition)\b', edition, flags=re.IGNORECASE))
