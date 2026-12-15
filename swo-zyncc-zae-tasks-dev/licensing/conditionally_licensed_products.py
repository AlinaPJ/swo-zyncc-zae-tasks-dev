# %%

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from identification.validators import (
    check_if_ebs_user_uses_custom_partitioned_objects,
    is_multitenant_db_feature_licensable,
)
from inventory.products import ProductName
from shared import consolidated_paths as paths


def is_multitenant_product_licensable(product):
    path_from_product_to_db_feature = paths.SoftwareProduct.to_db_feature
    db_feature = db.get_one_related(product, path_from_product_to_db_feature)

    return is_multitenant_db_feature_licensable(db_feature)


def is_partitioning_product_licensable(product):
    path_from_product_to_db_feature = paths.SoftwareProduct.to_db_feature
    db_feature = db.get_one_related(product, path_from_product_to_db_feature)

    path_to_software_product = paths.ConsolidatedDbFeature.to_software_component

    try:
        if db.get_related(db_feature, path_to_software_product, name='e-business suite'):
            return check_if_ebs_user_uses_custom_partitioned_objects(db_feature)
        else:
            return True
    except ObjectDoesNotExist:
        return True


def is_never_licensable_but_used(product):
    return False


# Products that can be in an unlicensable state while being used, so should still appear in reports
# Functions as part of this are expected to return a boolean, True if licensable and False if not licensable but used
# They should also return an error if the product is not licensable and not used
CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS = {
    ProductName.ORACLE_DB_OPTION_MULTITENANT.value: is_multitenant_product_licensable,
    ProductName.ORACLE_DB_OPTION_OLAP.value: is_never_licensable_but_used,
    ProductName.ORACLE_DB_OPTION_PARTITIONING.value: is_partitioning_product_licensable,
    ProductName.ORACLE_DB_OPTION_SPATIAL_AND_GRAPH.value: is_never_licensable_but_used,
}


def get_product_conditional_yes(product):
    """Return Yes* if not licensable but used and Yes if licensed."""
    product_validator = CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS[product.name]
    if not product_validator(product):
        return 'Yes*'
    return 'Yes'
