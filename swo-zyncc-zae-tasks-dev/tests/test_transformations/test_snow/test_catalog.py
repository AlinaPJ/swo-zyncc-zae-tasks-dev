# %%
import re

from zae_data_models import snow

from taskrunner.test.factories import snow_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from transformations import lookup_tables
from transformations.snow import loaders, transformers, validators
from transformations.snow.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin

AZURE_SECTION = (
    'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers without hypervisor (Azure model)'
)
AMAZON_SECTION = (
    'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers without hypervisor (Amazon)'
)
VMWARE_SECTION = 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from AllComputers without hypervisor'
GENERIC_SECTION = 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllComputers without hypervisor'


def _like_to_regex(pattern):
    return '^' + re.escape(pattern).replace('%', '.*') + '$'


def _matches(row, filters):
    """Evaluate the subset of filter operators used by the AllComputers sections without hypervisor."""
    for key, expected in filters.items():
        field, _, operator = key.partition('__')
        value = row.get(field)
        if operator == '':
            matched = value == expected
        elif operator == 'in':
            matched = value in expected
        elif operator == 'notin':
            matched = value not in expected
        elif operator == 'like':
            matched = re.search(_like_to_regex(expected), str(value)) is not None
        elif operator == 'notlike':
            matched = re.search(_like_to_regex(expected), str(value)) is None
        elif operator == 'regex':
            matched = re.search(expected, str(value)) is not None
        elif operator == 'notregex':
            matched = re.search(expected, str(value)) is None
        else:
            raise AssertionError(f'Unsupported filter operator {operator!r} in {key!r}')
        if not matched:
            return False
    return True


class SnowCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def test_all_computers_os_sections_resolve_original_os(self):
        raw_data = snow.AllComputers(operating_system='VMware ESXi 7.0', operating_system_normalized=None)
        for section in TRANSFORMATIONS:
            os_transformer = section.get('transformers', {}).get('operating_system_normalized')
            if section['model_class'] is snow.AllComputers and os_transformer:
                with self.subTest(section=section['name']):
                    self.assertFalse(section['validators']['operating_system_normalized'](None, raw_data))
                    result = os_transformer(None, raw_data)
                    self.assertEqual('esxi', result['name'])
                    self.assertIsNone(raw_data.operating_system_normalized)

    def test_other_snow_models_do_not_use_all_computers_os_wrappers(self):
        for section in TRANSFORMATIONS:
            if section['model_class'] is not snow.AllComputers:
                with self.subTest(section=section['name']):
                    self.assertNotIn(
                        validators.all_computers_operating_system,
                        section.get('validators', {}).values(),
                    )
                    self.assertNotIn(
                        transformers.all_computers_operating_system,
                        section.get('transformers', {}).values(),
                    )

    def matching_all_computers_sections_without_hypervisor(self, manufacturer, model):
        row = {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer': manufacturer,
            'model': model,
        }
        return [
            transformation['name']
            for transformation in TRANSFORMATIONS
            if transformation['model_class'] is snow.AllComputers
            and transformation.get('filters', {}).get('hypervisor', '') is None
            and transformation['filters'].get('virtual') == 'Yes'
            and _matches(row, transformation['filters'])
        ]

    def test_azure_model_without_hypervisor_only_uses_azure_section(self):
        for manufacturer in [
            'VMware, Inc.',
            'Amazon EC2',
            'Amazon.com, Inc.',
            'Microsoft Corporation',
            'Red Hat',
            'Nutanix',
            'Unsupported Manufacturer',
        ]:
            with self.subTest(manufacturer=manufacturer):
                self.assertEqual(
                    [AZURE_SECTION],
                    self.matching_all_computers_sections_without_hypervisor(manufacturer, 'Azure'),
                )

    def test_non_azure_models_without_hypervisor_keep_their_own_section(self):
        for manufacturer, model, expected_section in [
            ('VMware, Inc.', 'VMware Virtual Platform', VMWARE_SECTION),
            ('Amazon EC2', 't3.large', AMAZON_SECTION),
            ('Red Hat', 'KVM', GENERIC_SECTION),
            ('QEMU', 'Standard PC (Q35 + ICH9, 2009)', GENERIC_SECTION),
        ]:
            with self.subTest(manufacturer=manufacturer, model=model):
                self.assertEqual(
                    [expected_section],
                    self.matching_all_computers_sections_without_hypervisor(manufacturer, model),
                )

    def test_supported_generic_virtual_manufacturers_use_only_generic_section(self):
        for manufacturer in lookup_tables.snow.snow_transformation_filters.ALL_COMPUTERS_GENERIC_VIRTUAL_MANUFACTURERS:
            with self.subTest(manufacturer=manufacturer):
                self.assertEqual(
                    [GENERIC_SECTION],
                    self.matching_all_computers_sections_without_hypervisor(manufacturer, 'Some Virtual Model'),
                )

    def test_unsupported_virtual_manufacturer_only_uses_manufacturer_check(self):
        self.assertEqual(
            ['Manufacturer check for virtual machines without hypervisor from AllComputers'],
            self.matching_all_computers_sections_without_hypervisor('Unsupported Manufacturer', 'Some Model'),
        )


class SnowOperatingSystemRoutingTest(ArangoZaeTestCase):
    def test_os_routing_prefers_normalized_and_uses_original_only_when_empty(self):
        expected_loaders = {
            'esxi': [loaders.all_computers_no_hypervisor_esxi_physical],
            'solaris': [loaders.all_computers_no_hypervisor_solaris_physical],
            'other': [
                loaders.all_computers_no_hypervisor_physical,
                loaders.all_computers_no_hypervisor_unknown_hardware,
            ],
        }
        cases = [
            ('No', None, 'VMware ESXi 7.0', 'esxi'),
            ('No', '', 'VMware ESXi 7.0', 'esxi'),
            ('No', 'VMware ESXi 7.0', 'Oracle Solaris 11.4', 'esxi'),
            ('No', 'Oracle Solaris 11.4', 'VMware ESXi 7.0', 'solaris'),
            ('No', None, 'Oracle Solaris 11.4', 'solaris'),
            ('No', None, 'Windows 10', 'other'),
            ('No', 'Unrecognized OS', 'VMware ESXi 7.0', 'other'),
            ('No', None, None, 'other'),
            (None, None, 'VMware ESXi 7.0', 'esxi'),
            (None, '', 'VMware ESXi 7.0', 'esxi'),
            (None, 'VMware ESXi 7.0', 'Windows 10', 'esxi'),
            (None, None, 'Oracle Solaris 11.4', 'other'),
            (None, None, None, 'other'),
        ]
        expectations = []
        for index, (virtual, normalized, original, expected) in enumerate(cases):
            raw_data = snow_factories.AllComputersFactory(
                computer_name=f'voyager-{index}',
                computer_types=None if virtual == 'No' else 'Physical Server',
                hypervisor=None,
                virtual=virtual,
                operating_system_normalized=normalized,
                operating_system=original,
            )
            expectations.append((raw_data, expected_loaders[expected]))

        matched_loaders = {raw_data._id: [] for raw_data, _ in expectations}
        for section in TRANSFORMATIONS:
            filters = section.get('filters', {})
            if section['model_class'] is snow.AllComputers and any(
                key.startswith(('operating_system_normalized__', 'operating_system__')) for key in filters
            ):
                for raw_data in self.db.filter(snow.AllComputers, **filters):
                    matched_loaders[raw_data._id].append(section['loader'])

        for raw_data, expected in expectations:
            with self.subTest(
                virtual=raw_data.virtual,
                normalized=raw_data.operating_system_normalized,
                original=raw_data.operating_system,
            ):
                self.assertCountEqual(expected, matched_loaders[raw_data._id])
