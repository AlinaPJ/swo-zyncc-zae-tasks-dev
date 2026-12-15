# %%
import json

from zae_data_models import products

from taskrunner.graphdb import db

from shared import consolidated_paths as paths

# %%
DRY_RUN = True

# %%
path_to_component = paths.SoftwareProduct.to_software_component
path_to_component_version_ne = paths.compose_field(path_to_component, 'version', 'ne')

# %%
software_products_missing_versions_from_component = db.filter(
    products.SoftwareProduct,
    version=None,
    **{
        path_to_component_version_ne: None,
    },
    select_related=[path_to_component],
)

# %%
# print unique product names
print({product.name for product in software_products_missing_versions_from_component})
# print count of products
print(len(software_products_missing_versions_from_component))

# %%
for product in software_products_missing_versions_from_component:
    count_covered_components = len(product._related[path_to_component])
    if count_covered_components == 1:
        if not DRY_RUN:
            db.update(product._id, {'version': product._related[path_to_component][0].version})
        else:
            product.version = product._related[path_to_component][0].version
    else:
        print(
            f'skipping {product._id} because it covers more than 1 SoftwareComponent (it covers {count_covered_components})',
        )

# %%
# Preview the result
print(json.dumps([product.dict() for product in software_products_missing_versions_from_component], indent=4))
