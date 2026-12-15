# %%
import csv
import tempfile

from enum import unique
from pathlib import Path
from unittest import mock

from zae_data_models import products, relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.consts import settings
from taskrunner.task_utils.reporting import ExcelReport, flatten_report_groups
from taskrunner.test.factories import (
    files_factories,
    fnms_factories,
    generic_factories,
    infrastructure_factories,
    products_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from augmentation.reports.fmw_details import MIDDLEWARE_DETAILS_HEADERS, filter_view
from identification.licensable_products import clear_allocated_licenses, save_allocated_licenses
from identification.reports.fmw_details import get_fmw_details_view
from inventory.utils import StrOrderedEnum
from shared import consolidated_paths as paths

TEST_DATA_PATH = (Path(__file__).parent.parent / 'testdata').resolve()


@unique
class DummyLicense(StrOrderedEnum):
    def __init__(self, full_name, edition):
        self.full_name = full_name
        self.edition = edition

    TEST1_SE = ('Test License 1', 'Standard Edition')
    TEST2_SE = ('Test License 2', 'Standard Edition')


class LicensableProductsTest(ArangoZaeTestCase):
    def test_clear_allocated_licenses(self):
        software_product = products_factories.SoftwareProductFactory()
        licensable_product = products_factories.SoftwareProductFactory()
        self.db.save_relation(licensable_product, relations.Covers(), software_product)

        path_to_covered_product = paths.TO_COVERED_SOFTWARE_PRODUCT

        with self.subTest('Software product counts before clearing allocated licenses'):
            self.assertEqual(1, len(self.db.filter(products.SoftwareProduct, **{path_to_covered_product: False})))
            self.assertEqual(1, len(self.db.filter(products.SoftwareProduct, **{path_to_covered_product: True})))

        clear_allocated_licenses()

        with self.subTest('Software product counts after clearing allocated licenses'):
            self.assertEqual(1, len(self.db.filter(products.SoftwareProduct, **{path_to_covered_product: False})))
            self.assertEqual(0, len(self.db.filter(products.SoftwareProduct, **{path_to_covered_product: True})))

    @mock.patch('identification.licensable_products.License', DummyLicense)
    def test_save_allocated_licenses(self):
        evidence_file = files_factories.EvidenceFileFactory(identified_type='apps_devices', name='reportsview.csv')
        raw_data_model = generic_factories.FileFactory(path='/opt/enterprise/wls/config.xml')
        extra_file = generic_factories.FileFactory(path='/opt/enterprise/wls/domain.xml')
        duplicate_file = generic_factories.FileFactory(path='/opt/enterprise/wls/domain.xml')
        unrelated_file = generic_factories.FileFactory(path='/opt/voyager/unrelated.xml')
        fnms_application = fnms_factories.ApplicationFactory(classification='freeware')

        machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name='domain1',
            ip_address='192.168.1.10',
            name='machine1',
            number_of_logical_processors=1,
            uuid='asdfqwer1234qwerasdf',
            vm_name='vm1',
        )

        machine1_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='tuxedo',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='12.2',
        )
        machine1_software_component_2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='10',
        )
        machine1_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='tuxedo',
            edition=None,
            customer_note=None,
            version='12.2',
        )
        machine1_software_product_2 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition=None,
            customer_note=None,
            version='10',
        )
        machine1_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST1_SE.name,
            edition=None,
        )
        machine1_licensable_product_2 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST2_SE.name,
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        for file in (extra_file, duplicate_file, unrelated_file):
            self.db.save_relation(file, relations.FoundIn(), evidence_file)
        for file in (extra_file, duplicate_file):
            self.db.save_relation(file, relations.Proves(), machine1_software_component_1)
        self.db.save_relation(raw_data_model, relations.Proves(), machine1_software_component_1)
        self.db.save_relation(raw_data_model, relations.Proves(), machine1_software_component_2)
        self.db.save_relation(fnms_application, relations.Proves(), machine1_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine1_software_component_2)
        self.db.save_relation(machine1_software_component_1, relations.IsOn(), machine1)
        self.db.save_relation(machine1_software_component_2, relations.IsOn(), machine1)
        self.db.save_relation(machine1_software_product_1, relations.Covers(), machine1_software_component_1)
        self.db.save_relation(machine1_software_product_2, relations.Covers(), machine1_software_component_2)
        self.db.save_relation(machine1_software_product_1, relations.BelongsTo(), machine1)
        self.db.save_relation(machine1_software_product_2, relations.BelongsTo(), machine1)
        self.db.save_relation(machine1_licensable_product_1, relations.Covers(), machine1_software_product_1)
        self.db.save_relation(machine1_licensable_product_2, relations.Covers(), machine1_software_product_2)

        machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name='domain1',
            ip_address='192.168.1.20',
            name='machine2',
            number_of_logical_processors=1,
            uuid='1234qwerasdfqwer1234',
            vm_name='vm1',
        )

        machine2_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='10',
        )
        machine2_software_component_2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='java development kit (public)',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='8',
        )
        machine2_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition=None,
            customer_note=None,
            version='10',
        )
        machine2_software_product_2 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='java development kit',
            edition='standard',
            customer_note=None,
            version='8',
        )
        machine2_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST2_SE.name,
            edition=None,
        )
        machine2_licensable_product_2 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST1_SE.name,
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine2_software_component_1)
        self.db.save_relation(raw_data_model, relations.Proves(), machine2_software_component_2)
        self.db.save_relation(fnms_application, relations.Proves(), machine2_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine2_software_component_2)
        self.db.save_relation(machine2_software_component_1, relations.IsOn(), machine2)
        self.db.save_relation(machine2_software_component_2, relations.IsOn(), machine2)
        self.db.save_relation(machine2_software_product_1, relations.Covers(), machine2_software_component_1)
        self.db.save_relation(machine2_software_product_2, relations.Covers(), machine2_software_component_2)
        self.db.save_relation(machine2_software_product_1, relations.BelongsTo(), machine2)
        self.db.save_relation(machine2_software_product_2, relations.BelongsTo(), machine2)
        self.db.save_relation(machine2_licensable_product_1, relations.Covers(), machine2_software_product_1)
        self.db.save_relation(machine2_licensable_product_2, relations.Covers(), machine2_software_product_2)

        machine3 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            ip_address=None,
            name='machine3',
            number_of_logical_processors=1,
            uuid='qwer1234qwerasdf',
            vm_name=None,
        )

        machine3_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='tuxedo',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='12.2',
        )
        machine3_software_component_2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='10',
        )
        machine3_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='tuxedo',
            edition=None,
            customer_note=None,
            version='12.2',
        )
        machine3_software_product_2 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition=None,
            customer_note=None,
            version='10',
        )
        machine3_licensable_product_1 = products_factories.SoftwareProductFactory(name=None, edition=None)
        machine3_licensable_product_2 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST2_SE.name,
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine3_software_component_1)
        self.db.save_relation(raw_data_model, relations.Proves(), machine3_software_component_2)
        self.db.save_relation(fnms_application, relations.Proves(), machine3_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine3_software_component_2)
        self.db.save_relation(machine3_software_component_2, relations.IsOn(), machine3)
        self.db.save_relation(machine3_software_component_2, relations.IsOn(), machine3)
        self.db.save_relation(machine3_software_component_1, relations.IsOn(), machine3)
        self.db.save_relation(machine3_software_product_1, relations.Covers(), machine3_software_component_1)
        self.db.save_relation(machine3_software_product_2, relations.Covers(), machine3_software_component_2)
        self.db.save_relation(machine3_software_product_1, relations.BelongsTo(), machine3)
        self.db.save_relation(machine3_software_product_2, relations.BelongsTo(), machine3)
        self.db.save_relation(machine3_licensable_product_1, relations.Covers(), machine3_software_product_1)
        self.db.save_relation(machine3_licensable_product_2, relations.Covers(), machine3_software_product_2)

        machine4 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            ip_address=None,
            name='machine4',
            number_of_logical_processors=1,
            uuid=None,
            vm_name=None,
        )

        machine4_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='tuxedo',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='8',
        )
        machine4_software_component_2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='java development kit (public)',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='8',
        )
        machine4_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='tuxedo',
            edition=None,
            customer_note=None,
            version='8',
        )
        machine4_software_product_2 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='java development kit',
            edition='standard',
            customer_note=None,
            version='8',
        )
        machine4_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST2_SE.name,
            edition=None,
        )
        machine4_licensable_product_2 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST1_SE.name,
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine4_software_component_1)
        self.db.save_relation(raw_data_model, relations.Proves(), machine4_software_component_2)
        self.db.save_relation(fnms_application, relations.Proves(), machine4_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine4_software_component_2)
        self.db.save_relation(machine4_software_component_1, relations.IsOn(), machine4)
        self.db.save_relation(machine4_software_component_2, relations.IsOn(), machine4)
        self.db.save_relation(machine4_software_product_1, relations.Covers(), machine4_software_component_1)
        self.db.save_relation(machine4_software_product_2, relations.Covers(), machine4_software_component_2)
        self.db.save_relation(machine4_software_product_1, relations.BelongsTo(), machine4)
        self.db.save_relation(machine4_software_product_2, relations.BelongsTo(), machine4)
        self.db.save_relation(machine4_licensable_product_1, relations.Covers(), machine4_software_product_1)
        self.db.save_relation(machine4_licensable_product_2, relations.Covers(), machine4_software_product_2)

        machine5_1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            ip_address=None,
            name='machine5',
            number_of_logical_processors=1,
            uuid=None,
            vm_name=None,
        )

        machine5_1_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version=None,
        )
        machine5_1_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition=None,
            customer_note=None,
            version=None,
        )
        machine5_1_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST2_SE.name,
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine5_1_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine5_1_software_component_1)
        self.db.save_relation(machine5_1_software_component_1, relations.IsOn(), machine5_1)
        self.db.save_relation(machine5_1_software_product_1, relations.Covers(), machine5_1_software_component_1)
        self.db.save_relation(machine5_1_software_product_1, relations.BelongsTo(), machine5_1)
        self.db.save_relation(machine5_1_licensable_product_1, relations.Covers(), machine5_1_software_product_1)

        machine5_2 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name='domain1',
            ip_address=None,
            name='machine2',
            number_of_logical_processors=1,
            uuid=None,
            vm_name=None,
        )

        machine5_2_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='java development kit (public)',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version=None,
        )
        machine5_2_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='java development kit',
            edition='standard',
            customer_note=None,
        )
        machine5_2_licensable_product_1 = products_factories.SoftwareProductFactory(name='NOT_VALID', edition=None)

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine5_2_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine5_2_software_component_1)
        self.db.save_relation(machine5_2_software_component_1, relations.IsOn(), machine5_2)
        self.db.save_relation(machine5_2_software_product_1, relations.Covers(), machine5_2_software_component_1)
        self.db.save_relation(machine5_2_software_product_1, relations.BelongsTo(), machine5_2)
        self.db.save_relation(machine5_2_licensable_product_1, relations.Covers(), machine5_2_software_product_1)

        machine5_3 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            ip_address='192.168.1.20',
            name='machine2',
            number_of_logical_processors=1,
            uuid=None,
            vm_name=None,
        )

        machine5_3_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='tuxedo',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version=None,
        )
        machine5_3_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='tuxedo',
            edition=None,
            customer_note=None,
        )
        machine5_3_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=f'{DummyLicense.TEST1_SE.name}, {DummyLicense.TEST2_SE.name}',
            edition=None,
        )

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine5_3_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine5_3_software_component_1)
        self.db.save_relation(machine5_3_software_component_1, relations.IsOn(), machine5_3)
        self.db.save_relation(machine5_3_software_product_1, relations.Covers(), machine5_3_software_component_1)
        self.db.save_relation(machine5_3_software_product_1, relations.BelongsTo(), machine5_3)
        self.db.save_relation(machine5_3_licensable_product_1, relations.Covers(), machine5_3_software_product_1)

        machine6 = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            ip_address='192.168.1.50',
            name=None,
            number_of_logical_processors=1,
            uuid=None,
            vm_name=None,
        )

        machine6_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='8',
        )
        machine6_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition='standard',
            customer_note=None,
            version='8',
        )
        machine6_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST1_SE.name,
            edition=None,
        )
        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine6_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine6_software_component_1)
        self.db.save_relation(machine6_software_component_1, relations.IsOn(), machine6)
        self.db.save_relation(machine6_software_product_1, relations.Covers(), machine6_software_component_1)
        self.db.save_relation(machine6_software_product_1, relations.BelongsTo(), machine6)
        self.db.save_relation(machine6_licensable_product_1, relations.Covers(), machine6_software_product_1)

        machine7 = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        machine7_software_component_1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            publisher='oracle',
            version='8',
        )
        machine7_software_product_1 = products_factories.SoftwareProductFactory(
            _reliability=90,
            name='weblogic server',
            edition='standard',
            customer_note=None,
            version='8',
        )
        machine7_licensable_product_1 = products_factories.SoftwareProductFactory(
            name=DummyLicense.TEST1_SE.name,
            edition=None,
        )
        machine7_including_product = products_factories.SoftwareProductFactory(name='invalid product', edition=None)
        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), machine7_software_component_1)
        self.db.save_relation(fnms_application, relations.Proves(), machine7_software_component_1)
        self.db.save_relation(machine7_software_component_1, relations.IsOn(), machine7)
        self.db.save_relation(machine7_software_product_1, relations.Covers(), machine7_software_component_1)
        self.db.save_relation(machine7_software_product_1, relations.BelongsTo(), machine7)
        self.db.save_relation(machine7_licensable_product_1, relations.Covers(), machine7_software_product_1)
        self.db.save_relation(machine7_including_product, relations.Covers(), machine7_licensable_product_1)

        fmw_view = get_fmw_details_view()
        for view in (fmw_view, filter_view(fmw_view, MIDDLEWARE_DETAILS_HEADERS)):
            self.assertIn(
                ('Source', 'File Path'),
                {field.column_key for field in flatten_report_groups(view['header'])},
            )
            file_paths = [
                field.value
                for machine_line in view['data']
                for product_line in machine_line['children']
                for field in flatten_report_groups(product_line['data'])
                if field.column_key == ('Source', 'File Path')
            ]
            self.assertIn('/opt/enterprise/wls/config.xml\n/opt/enterprise/wls/domain.xml', file_paths)
            self.assertTrue(all('/opt/voyager/unrelated.xml' not in value for value in file_paths))

        with tempfile.NamedTemporaryFile(suffix='.xlsx') as tmpfile:
            with ExcelReport(tmpfile.name) as report:
                report.add_styled_nested_data_sheet(
                    **fmw_view,
                    name='Middleware Configuration',
                )

            test_excel_file = Path(tmpfile.name).read_bytes()

            result = save_allocated_licenses(test_excel_file)

        expected_counts = {
            'saved': 9,
            'not_allocated': 1,
            'more_than_one_allocated': 1,
            'not_valid': 1,
            'software_products_not_found': 0,
            'including_products_not_valid': 1,
        }
        with self.subTest('Expected number of licenses and status report link in result'):
            self.assertEqual(
                expected_counts,
                result[0],
            )

            self.assertEqual('/download/output/file~5_license_allocation_status.csv', result[1])

        with self.subTest('Expected number of software products in database'):
            licensable_products = self.db.filter(
                products.SoftwareProduct,
                internal_note='Saved from Middleware Configuration sheet in uploaded fmw_details report',
            )
            self.assertEqual(9, len(licensable_products))

        with self.subTest('Expected number of lines in allocation status report'):
            with (settings.output_path / '5_license_allocation_status.csv').open() as csv_file:
                report_rows = [row for row in csv.DictReader(csv_file)]

            self.assertEqual(sum(expected_counts.values()), len(report_rows))

            row_counts_in_status_report = {
                status: len([row for row in report_rows if row['Status'] == status]) for status in expected_counts
            }

            self.assertEqual(expected_counts, row_counts_in_status_report)
