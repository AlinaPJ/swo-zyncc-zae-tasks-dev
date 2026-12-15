# %%
from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.generic import transformers


def is_in_lookup_version_info(value, raw_data_model):
    value = transformers.clean_version_info(value)

    return base_validators.is_in_lookup_or_partial(
        value,
        raw_data_model,
        table=lookup_tables.generic.java_version_components.JAVA_VERSION_COMPONENTS,
        partial_table=lookup_tables.generic.java_version_components.IGNORED_VERSION_INFO,
        table_name='generic.java_version_components.JAVA_VERSION_COMPONENTS',
        partial_table_name='generic.java_version_components.IGNORED_VERSION_INFO',
    )


def related_raw_physical_machine_indicates_physical(value, raw_data_model):
    """Validate if machine is a physical machine.

    Validate if a machine is physical based on RawPhysicalMachine manufacturer and model.
    If this indicates the machine is a virtual or cloud machine it should be ignored.

    """
    path_to_raw_physical_machine = raw_paths.GenericRawMachine.to_raw_physical_machine

    result = db.get_related(
        raw_data_model,
        path_to_raw_physical_machine,
    )

    if result and result[0].model is not None and result[0].manufacturer is not None:
        base_validators.lookup_machine_model_and_vendor(
            result[0].model,
            result[0],
            vendor_attribute='manufacturer',
            table_type='physical',
            generic=True,
        )
    elif result and result[0].model is not None:
        lookup_physical_machine(result[0].model, result[0])
    else:
        raise IgnoranceError(
            'There is no related RawPhysicalMachine or it could not be established whether this is a physical machine.',
        )


def lookup_physical_machine(value, raw_data_model):
    if value is None:
        raise IgnoranceError('This machine does not have the required hardware information.')

    try:
        base_validators.is_in_lookup_table(
            value,
            raw_data_model,
            lookup_tables.generic.machine.PHYSICAL_MODELS,
            'generic.machine_models.PHYSICAL_MODELS',
        )
    except ValidationError as error:
        processed_value = base_validators.make_lookup_key(value)
        if processed_value in {
            **lookup_tables.machine_models.VIRTUAL_MODELS,
            **lookup_tables.machine_models.CLOUD_MODELS,
            **lookup_tables.machine_models.UNKNOWN_MODELS,
        }:
            raise IgnoranceError('This is a virtual, cloud or unknown machine type.')
        else:
            raise error
