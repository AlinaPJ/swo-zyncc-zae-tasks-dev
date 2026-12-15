# %%
import ipaddress

from transformations import base_transformers, lookup_tables


def process_dns_name(value, raw_data_model):
    host_name = value if value and 'None' not in value else raw_data_model.vm_name

    return base_transformers.process_host_name(host_name, raw_data_model, numeric_suffix_as_name=True)


def ipaddress_transformer(value, raw_data_model):
    if not value:
        return {}
    else:
        return {'ip_address': str(ipaddress.ip_address(value))}


def logical_processors(value, raw_data_model):
    hyperthreading_available = base_transformers.make_boolean(
        raw_data_model.ht_available,
        raw_data_model,
        'hyperthreading_available',
        allow_none=True,
    )['hyperthreading_available']

    if hyperthreading_available:
        return {
            'number_of_logical_processors': str(
                int(raw_data_model.number_of_cpu) * int(raw_data_model.cores_per_cpu) * 2,
            ),
        }
    else:
        return {
            'number_of_logical_processors': str(int(raw_data_model.number_of_cpu) * int(raw_data_model.cores_per_cpu)),
        }


def hyperthreading(value, raw_data_model):
    """Currently VMware only supports Intel/AMD processors which have 2 threads per core if hyperthreading is available."""
    hyperthreading_available = base_transformers.make_boolean(
        value,
        raw_data_model,
        'hyperthreading_available',
        allow_none=True,
    )['hyperthreading_available']

    if hyperthreading_available:
        return {'threads_per_core': '2'}
    else:
        return {'threads_per_core': '1'}


def operating_system(value, raw_data_model):
    """Fallback to configuration file value to get operating system if it can not be extracted from the value."""
    if value:
        return base_transformers.lookup_or_empty(
            value,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        )
    elif raw_data_model.os_according_to_the_configuration_file:
        return base_transformers.lookup_or_empty(
            raw_data_model.os_according_to_the_configuration_file,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        )
    else:
        return {}


def host_serial_number(value, raw_data_model):
    """Fallback to service_tag to get serial number if it can not be extracted from the value."""
    if value is not None:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='serial_number')
    elif raw_data_model.service_tag is not None:
        return base_transformers.make_lowercase(raw_data_model.service_tag, raw_data_model, field_name='serial_number')
    else:
        return {}


def lookup_vcenter_version_soft(value, raw_data_model):
    if value is None:
        return {}

    try:
        return base_transformers.lookup(value, raw_data_model, table=lookup_tables.vmware.vmware.VCENTER_VERSIONS)
    except KeyError:
        return {}
