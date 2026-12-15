# %%
import ntpath

from os import path

from zae_data_models import sccm

from transformations import base_transformers, base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.utils import get_from_same_evidence_set


def singular_processor(value, raw_data_model):
    """Ensure only a single processor for this resource.

    In the future revise if there is any harm in having multiple processors listed within the v_GS_PROCESSOR file.
    For now this was only linked to VMware situations.

    """
    objects = get_from_same_evidence_set(
        raw_data_model,
        raw_data_model.__class__,
        resource_id=raw_data_model.resource_id,
    )
    if len(objects) > 1:
        raise ValidationError('There are more than one processor found for this machine.')


def v_gs_computer_system_indicates_physical(value, raw_data_model):
    objects = get_from_same_evidence_set(raw_data_model, sccm.VGsComputerSystem, resource_id=value)
    if len(objects) > 1:
        raise ValidationError('Multiple machine models were found for this machine.')
    elif len(objects) == 1:
        if not objects[0].model:
            raise IgnoranceError('There is no model field for this object.')

        try:
            base_validators.is_in_lookup_table(
                objects[0].model,
                raw_data_model,
                table={
                    **lookup_tables.machine_models.VIRTUAL_MODELS,
                    **lookup_tables.machine_models.CLOUD_MODELS,
                    **lookup_tables.machine_models.UNKNOWN_MODELS,
                },
            )
        except ValidationError:
            base_validators.is_in_lookup_table(
                objects[0].model,
                raw_data_model,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            )
        else:
            raise IgnoranceError('This is a virtual or cloud machine and thus indicates a non-physical cpu.')
    else:
        raise IgnoranceError('No machine models were found for this machine.')


def operating_system_publisher(value, raw_data_model):
    try:
        result = base_transformers.lookup(
            raw_data_model.caption,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            allow_none=True,
        )
    except KeyError:
        return {f"Value '{value}' is not found in the 'operating_system.OPERATING_SYSTEMS' lookup table"}
    else:
        if 'publisher' not in result:
            return base_validators.is_in_lookup_table_soft(
                value,
                raw_data_model,
                table=lookup_tables.operating_system.PUBLISHERS,
                table_name='operating_system.PUBLISHERS',
            )


def related_machine_name(value, raw_data_model):
    vgscomputersystem_objects = get_from_same_evidence_set(raw_data_model, sccm.VGsComputerSystem, resource_id=value)
    if len(vgscomputersystem_objects) > 1:
        names = {computer_system.name for computer_system in vgscomputersystem_objects}
        if len(names) > 1:
            raise ValidationError(f"Multiple entries were found for this machine (id='{value}') in VGsComputerSystem")
        return base_validators.host_name(vgscomputersystem_objects[0].name, raw_data_model)
    elif len(vgscomputersystem_objects) == 1:
        return base_validators.host_name(vgscomputersystem_objects[0].name, raw_data_model)

    vgsprocessors_objects = get_from_same_evidence_set(raw_data_model, sccm.VGsProcessor, resource_id=value)
    if len(vgsprocessors_objects) > 1:
        system_names = {processor.system_name for processor in vgsprocessors_objects}
        if len(system_names) > 1:
            raise ValidationError(f"Multiple entries were found for this machine (id='{value}') in VGsProcessor")
        return base_validators.host_name(vgsprocessors_objects[0].system_name, raw_data_model)
    elif len(vgsprocessors_objects) == 1:
        return base_validators.host_name(vgsprocessors_objects[0].system_name, raw_data_model)


def is_domain_name(value, raw_data_model):
    if (
        value
        and value not in ['NULL', 'WORKGROUP']
        and (value.startswith('-') or value.endswith('-') or '.' not in value)
    ):
        raise ValidationError(f"Value '{value}' is not a valid domain name.")


def java_file_is_in_lookup(value, raw_data_model):
    if '\\' in value:
        software_file = ntpath.join(value, raw_data_model.file_name)
    else:
        software_file = path.join(value, raw_data_model.file_name)

    return base_validators.is_in_lookup_or_partial(
        software_file,
        raw_data_model,
        table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
        partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
        table_name='fmw.installation_paths.INSTALLATION_PATHS',
        partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
    )
