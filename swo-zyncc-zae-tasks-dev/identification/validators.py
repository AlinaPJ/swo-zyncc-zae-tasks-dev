# %%
from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from identification import exceptions, utils
from licensing import exceptions as licensing_exceptions
from licensing.metric_functions import abstract_machine_paths
from licensing.metrics import METRICS
from shared import consolidated_paths as paths
from transformations import lookup_tables

EPM_DEFAULT_WBL_INSTANCE_NAMES = {
    'AdminServer',
    'FoundationServices0',
    'RaFramework0',
    'EssbaseAdminServices0',
    'AnalyticProviderServices0',
}

EPM_DEFAULT_WBL_CLUSTER_NAMES = {
    'FoundationServices',
    'RaFramework',
    'EssbaseAdminServices',
    'AnalyticProviderServices',
}


# %%
def noop(*args, **kwargs):
    """Do nothing."""


# %%
def get_contained_databases(database):
    """Check if database is container and have pluggable (contained) databases.

    If it does, return contained databases.
    If it does not, check if the database is contained itself and in that case get container and run function again with the container.
    If database is not contained and is not container return empty list.

    """
    path_to_contained_databases = paths.ConsolidatedDatabase.to_pluggable_database
    path_from_contained_database = paths.ConsolidatedDatabaseBase.to_container_database
    contained_databases = db.get_related(database, path_to_contained_databases, name__notin=('pdb$seed', 'cdb$root'))

    if not contained_databases:
        try:
            container_database = db.get_one_related(database, path_from_contained_database)
            contained_databases = get_contained_databases(container_database)
        except ObjectDoesNotExist:
            raise exceptions.ValidationError('Database is not a container nor is contained')

    return contained_databases


# %%
def is_multitenant_db_feature_licensable(db_feature):
    """Check if multitenant db feature meets requirements to create a product.

    The databases before 19.c are considered in single-tenant mode if there is only one custom pluggable
    db (PDB) next to PDB$SEED, therefore it needs to have at least 2 PDBs (pluggable/contained databases)
    in order to have multitenant feature licensable.

    The databases from 19.c and up are considered in single-tenant mode if there are only three custom pluggable
    db (PDB) next to PDB$SEED, therefore it needs to have at least 4 PDBs (pluggable/contained databases)
    in order to have multitenant feature licensable.

    If the database has 1 or more PDBs (pluggable/contained databases) but less than the licensable amount
    we still want to include it in reports so we do not raise an exception.

    """
    path_to_database = paths.ConsolidatedDbFeature.to_database

    path_to_declaration = paths.ConsolidatedDbFeature.to_database_completeness
    proven_by_provided = db.get_related(db_feature, path_to_declaration)
    try:
        database = db.get_one_related(db_feature, path_to_database)
        contained_databases = get_contained_databases(database)
        oracle_database_version = utils.find_software_version_for_db_feature(db_feature)
    except ObjectDoesNotExist:
        raise exceptions.ValidationError('DbFeature does not belong to any database')

    min_number_of_contained_databases_for_multitenant = (
        2 if oracle_database_version in lookup_tables.database.ORACLE_DATABASE_VERSIONS_BEFORE_19 else 4
    )

    if not proven_by_provided and len(contained_databases) == 0:
        raise exceptions.ValidationError('No contained databases found, multitenant does not apply')

    # Returns True if licensable and False if unlicensable
    return proven_by_provided or len(contained_databases) >= min_number_of_contained_databases_for_multitenant


def check_if_should_be_enterprise_edition(software_component):
    """Check if the software product should be Enterprise edition by running all SE and SE1-2 metrics.

    Run the SE and SE1-2 metrics on the abstract_machine this software_component is on.
    If any of the metrics return an output then stop and raise a ValidationError (Standard Edition is correct),
    otherwise, if they all throw InapplicableError or their outputs are all empty,
    then return None (should be Enterprise Edition).

    """
    abstract_machine = db.get_one_related(
        software_component,
        paths.ConsolidatedSoftwareComponent.to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    metrics = [metric for metric in METRICS if metric['key'].endswith(('_SE', '_SE1-2'))]
    inapplicables = 0
    for metric in metrics:
        try:
            output, _, _ = metric['metric'](abstract_machine)
        except licensing_exceptions.InapplicableError:
            inapplicables += 1
            continue
        except licensing_exceptions.LicensingError:
            raise exceptions.ValidationError(
                f'Unable to determine if metric {metric["name"]} applies, assume it might, so do not apply EE',
            )
        if output:
            raise exceptions.ValidationError(
                f'Metric {metric["name"]} returned a non-empty output for {abstract_machine._id}, EE does not apply',
            )
    # TODO: This should never happen, but there are scenarios (at time of writing) where InapplicableError is not thrown
    # For example, if the abstract machine is part of a nested virtual infrastructure, it would be non-physical,
    # but that would just result in an empty output and a non-physical Warning, but no InapplicableError
    if inapplicables != len(metrics):
        raise exceptions.ValidationError(
            f'Not all SE/SE1-2 metrics raised an InapplicableError for {abstract_machine._id}, EE does not apply',
        )


def check_if_ebs_user_uses_custom_partitioned_objects(db_feature):
    """Check if the EBS user uses custom partitioned objects.

    This function will create a path from the DbFeature/Database to the DbaObjects
    It will check if any of the DbaObjects start with 'XX' or contain 'EUL', 'FLOW', or 'HRMLDB'
    which are indicators of custom partitioned objects in EBS. If the Database is a standby database,
    it will create a path to the primary database and check the DbaObjects in the primary database
    for custom partitioned objects.

    """
    # makes path from dbfeature/database to dba_objects
    path_to_dba_objects = paths.ConsolidatedDbFeature.to_dba_objects

    # makes a path from the dbfeature to the secondary
    path_to_primary = paths.ConsolidatedDbFeature.to_primary_database_via_backs_up

    # makes a path from the dbfeature in secondary to the dba_objects in primary
    path_to_dba_objects_in_primary = paths.ConsolidatedDbFeature.to_dba_objects_via_primary_database

    primary_database = db.get_related(
        db_feature,
        path_to_primary,
        db_role='PRIMARY',
    )

    # if there is a path to primary, get the dba_objects in primary
    if primary_database:
        partitioned_objects = db.get_related(
            db_feature,
            path_to_dba_objects_in_primary,
        )
    else:
        partitioned_objects = db.get_related(
            db_feature,
            path_to_dba_objects,
        )

    substrings = ['EUL', 'FLOW', 'HRMLDB']
    return any(
        partitioned_object
        for partitioned_object in partitioned_objects
        if partitioned_object.object_name.startswith('XX')
        or any(substring for substring in substrings if substring in partitioned_object.object_name)
    )


def get_wbl_instance_names(software_component):
    """Return WebLogic instance names from both Has and IsAllocatedTo domain relations."""
    path_to_instances_via_has = paths.ConsolidatedSoftwareComponentCatalog.to_wbl_instance_via_wbl_domain
    path_to_instances_via_is_allocated_to = (
        paths.ConsolidatedSoftwareComponentCatalog.to_wbl_instance_via_is_allocated_wbl_domain
    )
    instances_via_has = db.get_related(software_component, path_to_instances_via_has)
    instances_via_is_allocated_to = db.get_related(software_component, path_to_instances_via_is_allocated_to)
    return {instance.name for instance in (*instances_via_has, *instances_via_is_allocated_to)}


def _get_wbl_cluster_names(software_component):
    """Return WebLogic cluster names from both Has and IsAllocatedTo domain relations."""
    path_to_clusters_via_has = paths.ConsolidatedSoftwareComponentCatalog.to_wbl_cluster_via_wbl_domain
    path_to_clusters_via_is_allocated_to = (
        paths.ConsolidatedSoftwareComponentCatalog.to_wbl_cluster_via_is_allocated_wbl_domain
    )
    clusters_via_has = db.get_related(software_component, path_to_clusters_via_has)
    clusters_via_is_allocated_to = db.get_related(software_component, path_to_clusters_via_is_allocated_to)
    return {cluster.name for cluster in (*clusters_via_has, *clusters_via_is_allocated_to)}


def check_if_epm_has_only_default_wbl_instances(software_component):
    """Allow SE RU only when discovered EPM clusters/instances are from default sets."""
    cluster_names = _get_wbl_cluster_names(software_component)
    non_default_cluster_names = cluster_names - EPM_DEFAULT_WBL_CLUSTER_NAMES
    if non_default_cluster_names:
        raise exceptions.ValidationError(
            f'Non-default EPM WebLogic clusters detected: {sorted(non_default_cluster_names)}',
        )

    instance_names = get_wbl_instance_names(software_component)
    non_default_instance_names = instance_names - EPM_DEFAULT_WBL_INSTANCE_NAMES
    if non_default_instance_names:
        raise exceptions.ValidationError(
            f'Non-default EPM WebLogic instances detected: {sorted(non_default_instance_names)}',
        )


def check_if_epm_has_non_default_wbl_instances(software_component):
    """Allow EE when any non-default EPM cluster or instance name is present."""
    cluster_names = _get_wbl_cluster_names(software_component)
    non_default_cluster_names = cluster_names - EPM_DEFAULT_WBL_CLUSTER_NAMES

    instance_names = get_wbl_instance_names(software_component)
    non_default_instance_names = instance_names - EPM_DEFAULT_WBL_INSTANCE_NAMES
    if not non_default_cluster_names and not non_default_instance_names:
        raise exceptions.ValidationError('No non-default EPM WebLogic clusters/instances found')


def check_has_ebs_and_other_middleware_components(software_component):
    """Check if the machine has other middleware components alongside EBS.

    Used for IAS EE/RU scenarios where we need to verify the machine is running
    other middleware alongside E-Business Suite (not just EBS alone).
    EBS components are already checked by the catalog filter.
    """
    other_middleware = [
        'agile product lifecycle management',
        'atg',
        'data integrator',
        'essbase agent',
        'essbase server cluster',
        'essbase',
        'global order promising server',
        'retail allocation',
        'retail integration bus - merchandising services',
        'retail integration bus - price management',
        'retail integration bus - store inventory management',
        'retail integration bus - transformation and address filter/router (tafr)',
        'retail integration bus - warehouse management system',
        'retail integration bus',
        'retail invoice matching',
        'retail merchandising system webhelp app',
        'retail portlets application',
        'retail predictive application server fusion client',
        'retail price management',
        'retail service layer',
        'retail store inventory management',
        'retail warehouse management system',
        'retail workspace dashboards',
        'retail',
        'sas',
        'webcenter',
    ]

    try:
        machine = db.get_one_related(software_component, paths.ConsolidatedSoftwareComponent.to_abstract_machine)
    except ObjectDoesNotExist:
        raise exceptions.ValidationError('Software component is not on any machine')

    # Check for other middleware components
    other_found = db.get_related(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        name__in=other_middleware,
    )

    if not other_found:
        raise exceptions.ValidationError(f'No other middleware components found on machine {machine._id}')

    # Validation passes
    return None
