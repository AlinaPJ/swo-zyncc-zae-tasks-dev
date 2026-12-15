# %%
from zae_data_models import products, relations

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import consolidated_paths as paths
from transformations.ebs.transformers import get_oldest_ebs_collection_date
from transformations.sap.transformers import get_oldest_sap_measurement_date

# %%
INPUT = ['identification']
OUTPUT = ['products_linked_to_individuals']

# %%
path_to_ebs_authorization = paths.SoftwareProductCoverage.to_ebs_responsibility_via_authorization
path_to_sap_authorization = paths.SoftwareProductCoverage.to_sap_authorization_via_transaction_and_role

path_from_ebs_authorization_to_individual = paths.ConsolidatedEbsAuthorization.to_individual
path_from_sap_authorization_to_individual = paths.ConsolidatedSapAuthorization.to_individual

paths_to_authorization = [
    path_to_ebs_authorization,
    path_to_sap_authorization,
]

path_to_software_component = paths.SoftwareProductCoverage.to_software_component
path_to_db_feature = paths.SoftwareProductCoverage.to_db_feature
path_to_oem_feature = paths.SoftwareProductCoverage.to_oem_feature


# %%
def get_individuals_for_product(software_product):
    for path_to_authorization in paths_to_authorization:
        if path_to_authorization == path_to_ebs_authorization:
            individuals = [
                individual
                for authorization in software_product._related[path_to_ebs_authorization]
                if (
                    (authorization.valid_from is None or authorization.valid_from <= get_oldest_ebs_collection_date())
                    and (authorization.valid_to is None or authorization.valid_to >= get_oldest_ebs_collection_date())
                )
                for individual in db.get_related(authorization, path_from_ebs_authorization_to_individual)
            ]
        elif path_to_authorization == path_to_sap_authorization:
            individuals = [
                individual
                for authorization in software_product._related[path_to_sap_authorization]
                if authorization.valid_to >= get_oldest_sap_measurement_date()
                for individual in db.get_related(authorization, path_from_sap_authorization_to_individual)
            ]
        else:
            raise NotImplementedError('Currently only EBS and SAP are implemented')

        if individuals:
            return individuals


# %%
def link_products_to_individuals(*args):
    software_products = db.filter_iter(
        products.SoftwareProduct,
        select_related=paths_to_authorization,
        **{
            path_to_software_component: False,
            path_to_db_feature: False,
            path_to_oem_feature: False,
        },
    )
    errors = []

    with db.create_batch() as batch_db:
        for software_product in software_products:
            individuals = get_individuals_for_product(software_product)
            if individuals:
                for individual in individuals:
                    batch_db.save_relation(software_product, relations.BelongsTo(), individual)
            else:
                errors.append(f"No individual found for software product '{software_product._id}'")

    return {
        'errors': errors,
    }


# %%
def run(*args):
    result = link_products_to_individuals()
    error_count = len(result['errors'])

    if error_count:
        report_result(count=error_count, status=Impact.ERROR, message=f'{error_count} software product(s) with errors')

    return {'products_linked_to_individuals': result}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
