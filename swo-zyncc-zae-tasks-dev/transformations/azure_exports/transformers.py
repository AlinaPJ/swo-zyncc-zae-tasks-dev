# %%
import json

from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_transformers, lookup_tables

# Path from ResourceProperties to the Resource it belongs to
_path_to_resource = raw_paths.AzureExportsResourceProperties.to_resource


def transform_os_combined(value, raw_data_model):
    """Transform OS by concatenating os_type and os_version, then looking up.

    The value is os_type; os_version is read from raw_data_model.

    """
    os_type = value
    os_version = raw_data_model.os_version

    combined = os_type if not os_version else f'{os_type} {os_version}'
    return base_transformers.lookup(
        combined,
        raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
    )


def transform_resource_name(value, raw_data_model):
    resource = db.get_one_related(raw_data_model, _path_to_resource)
    return base_transformers.process_host_name(value=resource.name, raw_data_model=raw_data_model)


def transform_sql_paas_resource_info(value, raw_data_model):
    """Transform _id for SQL PaaS: fetch name and type from related Resource.

    Returns the resource name (lowercased) and resource type (lowercased) for use
    in the loader. What the name represents depends on the resource type:
    - databases: database name / db instance name
    - elasticpools: elastic pool name
    """
    resource = db.get_one_related(raw_data_model, _path_to_resource)
    name = resource.name if resource else None
    resource_type = resource.type if resource else None

    return {
        'name': base_transformers.make_lowercase(name, raw_data_model, 'name', allow_none=True)['name'],
        'resource_type': base_transformers.make_lowercase(
            resource_type,
            raw_data_model,
            'resource_type',
            allow_none=True,
        )['resource_type'],
    }


def transform_sql_image(value, raw_data_model):
    """Transform the SQL image field (e.g. 'SQL2019-WS2019') into SoftwareComponent data.

    Extracts the SQL Server version from the image string.
    """
    sql_info, _, os_info = value.partition('-')
    return {
        'os': base_transformers.lookup(
            os_info,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        ),
        'sql': base_transformers.lookup(
            sql_info,
            raw_data_model,
            table=lookup_tables.database.SOFTWARE_COMPONENTS,
        ),
    }


def compute_sql_paas_additional_info(value, raw_data_model):
    """Transform the sku JSON field into structured data for the SQL PaaS loader.

    Parses the sku JSON and extracts the fields needed to build the graph structure.
    Uses make_lowercase with allow_none for fields that may be None.
    """
    sku_str = raw_data_model.sku
    if not sku_str:
        return {}

    try:
        sku = json.loads(sku_str)
    except (json.JSONDecodeError, TypeError):
        return {}

    sku_name = sku.get('name', '')
    sku_tier = sku.get('tier')
    family = sku.get('family')

    # Extract elastic pool name from properties if this is a pool member
    elastic_pool_name = None
    if sku_name.lower() == 'elasticpool':
        elastic_pool_name = _extract_elastic_pool_name(raw_data_model)

    return {
        'sku_name': base_transformers.make_lowercase(sku_name, raw_data_model, 'sku_name')['sku_name'],
        'sku_tier': base_transformers.make_lowercase(sku_tier, raw_data_model, 'sku_tier', allow_none=True)['sku_tier'],
        'capacity': base_transformers.make_integer(sku.get('capacity'), raw_data_model, 'capacity', allow_none=True)[
            'capacity'
        ],
        'family': base_transformers.make_lowercase(family, raw_data_model, 'family', allow_none=True)['family'],
        'elastic_pool_name': elastic_pool_name,
    }


def azure_power_state(value, raw_data_model, allow_none=False):
    """Transform the Azure VM power state.

    Uses the POWERSTATES lookup table to map the raw value to a PowerState.
    """
    if allow_none and value is None:
        return {}

    powerstate_value = f'{value} azure'

    return base_transformers.lookup(
        powerstate_value,
        raw_data_model,
        table=lookup_tables.powerstates.POWERSTATES,
    )


# --- Private helpers ---
def _extract_elastic_pool_name(raw_data_model):
    """Extract the elastic pool name from properties.elasticPoolId.

    The elasticPoolId is a path like:
    /subscriptions/.../elasticPools/dsgdwhepool001
    Returns the last segment (pool name) lowercased, or None.
    """
    properties_str = raw_data_model.properties or '{}'
    try:
        props = json.loads(properties_str)
    except (json.JSONDecodeError, TypeError):
        return None

    elastic_pool_id = props.get('elasticPoolId', '')
    if not elastic_pool_id:
        return None

    # Extract the pool name from the last path segment
    pool_name = elastic_pool_id.rstrip('/').rsplit('/', 1)[-1]
    return pool_name.lower() if pool_name else None
