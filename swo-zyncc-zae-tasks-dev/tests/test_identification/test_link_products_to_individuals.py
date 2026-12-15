# %%
from datetime import UTC, datetime, timedelta

from zae_data_models import relations

from taskrunner.test.factories import infrastructure_factories, products_factories, tangible_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification import link_products_to_individuals
from shared import consolidated_paths as paths


class LinkProductsToIndividualsTest(ArangoZaeTestCase):
    def test_link_products_to_individuals(self):
        individual = tangible_factories.ConsolidatedIndividualFactory()

        user = infrastructure_factories.ConsolidatedEbsUserFactory()
        # Authorized
        authorization = infrastructure_factories.ConsolidatedEbsAuthorizationFactory(
            valid_from=None,
            valid_to=None,
        )
        responsibility = infrastructure_factories.ConsolidatedEbsResponsibilityFactory()
        software_product_ebs = products_factories.SoftwareProductFactory()
        self.db.save_relation(individual, relations.Uses(), user)
        self.db.save_relation(user, relations.Has(), authorization)
        self.db.save_relation(authorization, relations.IsAuthorizedToUse(), responsibility)
        self.db.save_relation(software_product_ebs, relations.Covers(), responsibility)

        user = infrastructure_factories.ConsolidatedSapUserFactory()
        self.db.save_relation(individual, relations.Uses(), user)

        # Authorized
        valid_authorization = infrastructure_factories.ConsolidatedSapAuthorizationFactory(
            valid_to=datetime.now(UTC) + timedelta(days=10),
        )
        role = infrastructure_factories.ConsolidatedSapRoleFactory()
        transaction = infrastructure_factories.ConsolidatedSapTransactionFactory()
        software_product_sap = products_factories.SoftwareProductFactory()
        self.db.save_relation(user, relations.Has(), valid_authorization)
        self.db.save_relation(valid_authorization, relations.IsAuthorizedToUse(), role)
        self.db.save_relation(role, relations.IsAuthorizedFor(), transaction)
        self.db.save_relation(software_product_sap, relations.Covers(), transaction)

        # Not authorized
        invalid_authorization = infrastructure_factories.ConsolidatedSapAuthorizationFactory(
            valid_to=datetime.now(UTC) - timedelta(days=10),
        )
        role = infrastructure_factories.ConsolidatedSapRoleFactory()
        transaction = infrastructure_factories.ConsolidatedSapTransactionFactory()
        software_product_sap_unauthorized = products_factories.SoftwareProductFactory()
        self.db.save_relation(user, relations.Has(), invalid_authorization)
        self.db.save_relation(invalid_authorization, relations.IsAuthorizedToUse(), role)
        self.db.save_relation(role, relations.IsAuthorizedFor(), transaction)
        self.db.save_relation(software_product_sap_unauthorized, relations.Covers(), transaction)

        link_products_to_individuals.link_products_to_individuals()

        software_products = self.db.get_related(
            individual,
            paths.TO_SOURCE_SOFTWARE_PRODUCT,
        )

        self.assertCountEqual(
            [
                software_product_ebs,
                software_product_sap,
            ],
            software_products,
        )
