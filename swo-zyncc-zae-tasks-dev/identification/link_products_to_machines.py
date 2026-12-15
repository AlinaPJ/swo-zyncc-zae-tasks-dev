# %%
from zae_data_models import products, relations

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['products_linked_to_machines']

# %%
path_via_software_component = paths.SoftwareProductCoverage.to_abstract_machine_via_software_component
path_via_db_feature = paths.SoftwareProductCoverage.to_abstract_machine_via_db_feature
path_via_db_feature_for_contained_db = (
    paths.SoftwareProductCoverage.to_abstract_machine_via_db_feature_and_container_database
)
path_via_oem_feature = paths.SoftwareProductCoverage.to_abstract_machine_via_oem_feature

paths_to_abstract_machine = [
    path_via_software_component,
    path_via_db_feature,
    path_via_db_feature_for_contained_db,
    path_via_oem_feature,
]

path_to_sap_transaction = paths.SoftwareProductCoverage.to_sap_transaction
path_to_ebs_responsibility = paths.SoftwareProductCoverage.to_ebs_responsibility


# %%
def get_machines_for_product(software_product):
    for path_to_abstract_machine in paths_to_abstract_machine:
        abstract_machines = software_product._related[path_to_abstract_machine]
        if abstract_machines:
            return abstract_machines


# %%
def link_products_to_machines(*args):
    software_products = db.filter_iter(
        products.SoftwareProduct,
        select_related=paths_to_abstract_machine,
        **{
            path_to_sap_transaction: False,
            path_to_ebs_responsibility: False,
        },
    )
    errors = []

    with db.create_batch() as batch_db:
        for software_product in software_products:
            abstract_machines = get_machines_for_product(software_product)
            if abstract_machines:
                for abstract_machine in abstract_machines:
                    batch_db.save_relation(software_product, relations.BelongsTo(), abstract_machine)
            else:
                errors.append(f"No abstract machine found for software product '{software_product._id}'")

    return {
        'errors': errors,
    }


# %%
def run(*args):
    result = link_products_to_machines()
    error_count = len(result['errors'])

    if error_count:
        report_result(count=error_count, status=Impact.ERROR, message=f'{error_count} software product(s) with errors')

    return {'products_linked_to_machines': result}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
