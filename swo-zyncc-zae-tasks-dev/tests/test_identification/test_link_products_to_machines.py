# %%
from zae_data_models import relations

from taskrunner.test.factories import infrastructure_factories, products_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification import link_products_to_machines
from shared import consolidated_paths as paths


class LinkProductsToMachinesTest(ArangoZaeTestCase):
    def test_link_products_to_machines(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        software_product_component = products_factories.SoftwareProductFactory()
        self.db.save_relation(software_component, relations.IsOn(), machine)
        self.db.save_relation(software_product_component, relations.Covers(), software_component)

        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory()
        software_product_db_feature = products_factories.SoftwareProductFactory()
        self.db.save_relation(software_component, relations.Has(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        self.db.save_relation(db_feature, relations.BelongsTo(), database)
        self.db.save_relation(software_product_db_feature, relations.Covers(), software_component)

        contained_database = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory()
        software_product_contained_db_feature = products_factories.SoftwareProductFactory()
        self.db.save_relation(database, relations.Contains(), contained_database)
        self.db.save_relation(db_feature, relations.BelongsTo(), contained_database)
        self.db.save_relation(software_product_contained_db_feature, relations.Covers(), software_component)

        oem_feature = infrastructure_factories.ConsolidatedOemFeatureFactory()
        software_product_oem_feature = products_factories.SoftwareProductFactory()
        self.db.save_relation(oem_feature, relations.Manages(), db_instance)
        self.db.save_relation(software_product_oem_feature, relations.Covers(), software_component)

        link_products_to_machines.link_products_to_machines()

        software_products = self.db.get_related(
            machine,
            paths.TO_SOURCE_SOFTWARE_PRODUCT,
        )

        self.assertCountEqual(
            [
                software_product_component,
                software_product_db_feature,
                software_product_contained_db_feature,
                software_product_oem_feature,
            ],
            software_products,
        )
