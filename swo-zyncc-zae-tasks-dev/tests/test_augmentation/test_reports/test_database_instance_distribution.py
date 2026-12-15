from zae_data_models.infrastructure import SoftwareComponent

from taskrunner.test.utils import ZaeTestCase

from augmentation.reports.database_instance_distribution import sort_component_by_version


class TestSortComponentByVersion(ZaeTestCase):
    def test_sort_dotted_notation(self):
        software_components = [
            SoftwareComponent(version='1.0'),
            SoftwareComponent(version='1.1'),
            SoftwareComponent(version='1.2.3'),
            SoftwareComponent(version='1.3'),
        ]

        sorted_components = sorted(software_components, key=sort_component_by_version)

        self.assertEqual(
            ['1.0', '1.1', '1.2.3', '1.3'],
            [component.version for component in sorted_components],
        )

    def test_sort_non_dotted_notation(self):
        software_components = [
            SoftwareComponent(version='1.1'),
            SoftwareComponent(version='1.2'),
            SoftwareComponent(version='1c r1'),
            SoftwareComponent(version='1c'),
            SoftwareComponent(version='1.1'),
            SoftwareComponent(version='1c r1'),
            SoftwareComponent(version='2.0'),
            SoftwareComponent(version='2c r1'),
        ]

        sorted_components = sorted(software_components, key=sort_component_by_version)

        self.assertEqual(
            ['1c', '1.1', '1.1', '1c r1', '1c r1', '1.2', '2.0', '2c r1'],
            [component.version for component in sorted_components],
        )

    def test_sort_edition(self):
        software_components = [
            SoftwareComponent(version='1.0', edition='Bashir'),
            SoftwareComponent(version='1.1', edition='Doctor'),
            SoftwareComponent(version='1.1', edition='Bashir'),
            SoftwareComponent(version='1.2.3', edition='Bashir'),
            SoftwareComponent(version='1.3', edition='Bashir'),
        ]

        sorted_components = sorted(software_components, key=sort_component_by_version)

        self.assertEqual(
            [('1.0', 'Bashir'), ('1.1', 'Bashir'), ('1.1', 'Doctor'), ('1.2.3', 'Bashir'), ('1.3', 'Bashir')],
            [(component.version, component.edition) for component in sorted_components],
        )
