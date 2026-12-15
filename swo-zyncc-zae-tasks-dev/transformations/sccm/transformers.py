# %%
import ntpath

from contextlib import suppress
from os import path

from zae_data_models import sccm

from transformations import base_transformers, base_validators, lookup_tables
from transformations.utils import VALID, get_from_same_evidence_set


def processor_speed(value, raw_data_model, field_name='speed'):
    """Extract processor speed from the string and round it."""
    return {field_name: round(float(value.partition(' ')[0]))}


def threads_per_core(value, raw_data_model, field_name='threads_per_core'):
    return {field_name: int(int(raw_data_model.number_of_logical_processors) / int(raw_data_model.number_of_cores))}


def operating_system_publisher(value, raw_data_model):
    result = base_transformers.lookup_or_empty(
        raw_data_model.caption,
        raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
    )
    if 'publisher' not in result:
        return base_transformers.lookup_or_empty(value, raw_data_model, table=lookup_tables.operating_system.PUBLISHERS)
    else:
        return {}


def related_machine_name(value, raw_data_model):
    vgscomputersystem_objects = get_from_same_evidence_set(raw_data_model, sccm.VGsComputerSystem, resource_id=value)
    if vgscomputersystem_objects:
        return base_transformers.process_host_name(vgscomputersystem_objects[0].name, raw_data_model)
    vgsprocessors_objects = get_from_same_evidence_set(raw_data_model, sccm.VGsProcessor, resource_id=value)
    if vgsprocessors_objects:
        return base_transformers.process_host_name(vgsprocessors_objects[0].system_name, raw_data_model)

    return {}


def machine_type_distinction(value, raw_data_model):
    """Determine machine type based on VGsComputerSystem.

    If no matching VGsComputerSystem is available use is_virtual_machine field to
    to make a distinction between the machine types. If it has a value of '1' assume it is virtual.

    """
    objects = get_from_same_evidence_set(raw_data_model, sccm.VGsComputerSystem, resource_id=value)
    if objects and objects[0].model:
        if (
            objects[0].manufacturer
            and objects[0].manufacturer == 'Microsoft Corporation'
            and objects[0].model == 'Virtual Machine'
        ):
            if (raw_data_model.ad_site_name and 'azure' in raw_data_model.ad_site_name.lower()) or (
                raw_data_model.distinguished_name and 'azure' in raw_data_model.distinguished_name.lower()
            ):
                return {'machine_type': 'cloud'}
            else:
                return {'machine_type': 'virtual'}
        with suppress(KeyError):
            base_transformers.lookup(objects[0].model, objects[0], lookup_tables.machine_models.PHYSICAL_MODELS)
            return {'machine_type': 'physical'}
        with suppress(KeyError):
            base_transformers.lookup(objects[0].model, objects[0], lookup_tables.machine_models.CLOUD_MODELS)
            return {'machine_type': 'cloud'}
        with suppress(KeyError):
            base_transformers.lookup(objects[0].model, objects[0], lookup_tables.machine_models.VIRTUAL_MODELS)
            return {'machine_type': 'virtual'}
        return {
            'machine_type': 'unknown',
            'model': base_validators.make_lookup_key(objects[0].model),
        }
    else:
        if raw_data_model.is_virtual_machine == '1':
            return {'machine_type': 'virtual'}
        else:
            return {'machine_type': 'physical'}


def domain_name(value, raw_data_model):
    if value and value not in ['NULL', 'WORKGROUP']:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='domain_name')
    else:
        return {}


def lookup_java_file(value, raw_data_model):
    if value is None:
        software_file = raw_data_model.file_name
    elif '\\' in value:
        software_file = ntpath.join(value, raw_data_model.file_name)
    else:
        software_file = path.join(value, raw_data_model.file_name)

    result = base_transformers.lookup_or_partial(
        software_file,
        raw_data_model,
        table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
        partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    )

    if result == VALID:
        return {}
    else:
        return result


def virtual_or_cloud_related_v_r_system(value, raw_data_model):
    vr_systems = get_from_same_evidence_set(raw_data_model, sccm.VRSystem, resource_id=raw_data_model.resource_id)
    if not vr_systems:
        return {'machine_type': 'virtual'}

    vr_system = vr_systems[0]
    if raw_data_model.manufacturer == 'Microsoft Corporation' and (
        (vr_system.ad_site_name and 'azure' in vr_system.ad_site_name.lower())
        or (vr_system.distinguished_name and 'azure' in vr_system.distinguished_name.lower())
    ):
        return {'machine_type': 'cloud'}

    return {'machine_type': 'virtual'}
