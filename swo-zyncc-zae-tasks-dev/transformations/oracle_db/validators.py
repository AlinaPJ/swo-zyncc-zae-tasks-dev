# %%
import regex as re

from zae_data_models import files, oracle_db

from taskrunner.graphdb import db

from transformations.base_transformers import process_host_name
from transformations.base_validators import host_name, is_integer
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.utils import get_from_same_evidence_set


def is_standard_database_version(value, raw_data_model):
    if not value or not re.search(r'(\d+\.){4}\d+', value):
        raise ValidationError(f"Value '{value}' is not a standard database version string")


def at_least_one_container_with_dbid_of_database(value, raw_data_model):
    # Find the database
    databases = get_from_same_evidence_set(raw_data_model, oracle_db.VDatabase, dbid__ne=None)
    dbids = tuple({database.dbid for database in databases})

    containers = get_from_same_evidence_set(
        raw_data_model,
        raw_data_model.__class__,
        dbid__in=dbids,
        name__ne='CDB$ROOT',
    )

    if containers:
        raise ValidationError("Found V$Container with id in V$Database list but name is not 'CDB$ROOT'")


def check_for_non_cdb_mode(value, raw_data_model=None):
    non_cdb_settings = get_from_same_evidence_set(
        raw_data_model,
        oracle_db.GvParameter,
        name='enable_pluggable_database',
    )
    # TODO: expand this validation with a check on the instance id from gv$parameter and
    # compare it with gv$instance to see if we have an entry for each instance id.
    # if len(non_cdb_settings) != 1:
    #     raise ValidationError("Zero or multiple records found in GV$PARAMETER for 'enable_pluggable_database'")
    if not non_cdb_settings:
        raise IgnoranceError('There is no enable_pluggable_database found.')
    elif non_cdb_settings[0].value == 'FALSE':
        raise IgnoranceError('The database is running in non-CDB mode.')


def check_for_cluster_database_instances(value, raw_data_model, **filters):
    objects = get_from_same_evidence_set(raw_data_model, oracle_db.GvParameter, **filters)
    if not objects:
        raise ValidationError(
            f'For {raw_data_model._id}, no cluster_database_instances parameter could be found in the same GvParameter table',
        )
    is_integer(objects[0].value, raw_data_model=None)


def check_instances_are_mounted(value, raw_data_model, **filters):
    """Check if ALL GvInstance records in same evidence set show STATUS='MOUNTED'.

    This validator ensures processing only for fully MOUNTED databases where
    cluster_database_instances parameter is unavailable in GV$PARAMETER.
    Only passes if ALL instances are MOUNTED (not mixed state).
    """
    instances = get_from_same_evidence_set(raw_data_model, oracle_db.GvInstance)
    if not instances:
        raise ValidationError(f'For {raw_data_model._id}, no GvInstance records found in same evidence set')

    # Check if ALL instances are MOUNTED (not just some)
    mounted_instances = [instance for instance in instances if instance.status and 'MOUNTED' in instance.status.upper()]

    if len(mounted_instances) != len(instances):
        raise IgnoranceError('Not all instances are MOUNTED')


def check_host_name(value, raw_data_model, allow_none=False):
    """Extend host_name validation to check if at least one GvInstance is on same host as VInstance.

    First validate the host name of the value, then check if among all the GvInstances
    for the given evidence set and reference key there is at least one which has a host name
    matching the host from VInstance. In case the GvInstance is missing a domain name it
    is not required to match, but if it exists it has to match.

    """
    host_name(value, raw_data_model, allow_none)

    v_instances = db.filter(
        oracle_db.VInstance,
        _evidence_set_id=raw_data_model._evidence_set_id,
        _reference_key=raw_data_model._reference_key,
    )
    if not v_instances:
        raise ValidationError('Could not find relevant VInstance for host name validation')

    v_instance = v_instances[0]
    host_name(v_instance.host_name, v_instance, allow_none)
    v_result = process_host_name(v_instance.host_name, v_instance, allow_none)

    gv_instances = db.filter(
        oracle_db.GvInstance,
        _evidence_set_id=raw_data_model._evidence_set_id,
        _reference_key=raw_data_model._reference_key,
    )

    # Here we use a for-else loop. If we `break` then we don't enter the `else` block
    for gv_instance in gv_instances:
        host_name(gv_instance.host_name, gv_instance, allow_none)
        gv_result = process_host_name(gv_instance.host_name, gv_instance, allow_none)

        if ('ip_address' in v_result and v_result.get('ip_address') == gv_result.get('ip_address')) or (
            'name' in v_result
            and v_result.get('name') == gv_result.get('name')
            and not ('domain_name' in gv_result and v_result.get('domain_name') != gv_result.get('domain_name'))
        ):
            break
    else:
        raise ValidationError(
            f"No GvInstance found with a matching host to VInstance host name '{v_instance.host_name}'",
        )


def oracle_glas_no_banner_full_entry_same_reference_key(value, raw_data_model):
    evidence_set = db.filter(
        files.EvidenceSet,
        _id=raw_data_model._evidence_set_id,
    )
    if len(evidence_set) > 1:
        raise ValidationError(
            f"Multiple evidence sets found for: '{raw_data_model._evidence_set_id}' ('{evidence_set}')",
        )
    elif len(evidence_set) == 0:
        raise ValidationError(
            f"No evidence set found for: '{raw_data_model._evidence_set_id}'",
        )

    if evidence_set[0].type == 'oracle_lms':
        v_versions = db.filter(
            oracle_db.VVersion,
            _evidence_set_id=raw_data_model._evidence_set_id,
            _reference_key=raw_data_model._reference_key,
        )

        for v_version in v_versions:
            if getattr(v_version, 'banner_full', None):
                raise IgnoranceError('There is no enable_pluggable_database found.')
