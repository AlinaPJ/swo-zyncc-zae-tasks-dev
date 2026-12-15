# %%
from collections import defaultdict
from types import SimpleNamespace
from unittest import mock

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import ZaeTestCase

from identification.reports import fmw_details
from shared import consolidated_paths as paths


class TestFmwDetails(ZaeTestCase):
    def test_multi_value_cells_are_sorted_independently_of_related_record_order(self):
        machine = mock.Mock()
        machine._id = 'machine'
        machine.model_config = {'extra': 'allow'}
        machine.name = 'enterprise'
        component = mock.Mock()
        component._id = 'component'
        component.model_config = {'extra': 'allow'}
        product = mock.Mock()
        product._id = 'product'
        product.model_config = {'extra': 'allow'}
        component._related = defaultdict(list)
        component._related[paths.ConsolidatedSoftwareComponent.to_product] = [product]

        with (
            mock.patch.object(fmw_details.db, 'all_iter', return_value=[machine]),
            mock.patch.object(fmw_details.db, 'get_related_iter', return_value=[component]),
            mock.patch.object(fmw_details.db, 'get_related', return_value=[]),
            mock.patch.object(fmw_details.db, 'get_one_related', side_effect=ObjectDoesNotExist('not found', None)),
            mock.patch.object(fmw_details, 'create_machine_type_map', return_value={machine: 'virtual'}),
            mock.patch.object(fmw_details, 'get_application_products', return_value=[]),
            mock.patch.object(fmw_details, 'get_java_profile', return_value=None),
            mock.patch.object(fmw_details, 'get_java_product_classification', return_value=None),
            mock.patch.object(fmw_details, 'get_last_scanned_date', return_value=None),
            mock.patch.object(fmw_details.utils, 'machine_classifier', return_value=None),
            mock.patch.object(fmw_details.classifier, 'create_data', return_value=[]),
            mock.patch.object(fmw_details.classifier, 'get_licenses_for_products', return_value=(True, [], [])),
        ):
            for names in (['voyager', 'defiant', 'defiant', None], [None, 'defiant', 'voyager', 'defiant']):
                component._related[paths.ConsolidatedSoftwareComponent.to_wbl_domain] = [
                    SimpleNamespace(name=name) for name in names
                ]
                component._related[paths.ConsolidatedSoftwareComponent.to_wbl_cluster] = [
                    SimpleNamespace(name=name) for name in reversed(['voyager', 'defiant'])
                ]
                data = fmw_details.get_fmw_details_view()['data']
                software_fields = data[0]['children'][0]['data'][1].fields
                self.assertEqual(software_fields[5].value, 'defiant, voyager')
                self.assertEqual(software_fields[6].value, 'defiant, defiant, voyager')
