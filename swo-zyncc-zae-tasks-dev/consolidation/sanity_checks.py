# %% [markdown]
# # Consolidation sanity checks
#
# Perform and report on several sanity checks on the consolidated infrastructure data model.
# The performed queries return objects which do not pass the sanity checks.

# %%
from collections import defaultdict

from zae_data_models import infrastructure, microsoft, relations, tag
from zae_data_models.base_models import Record
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import aql, db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from identification.utils import COMPATIBLE_TYPES, get_all_machine_types
from shared import consolidated_paths as paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['consolidation_sanity']

PRIMARY_DATABASE_SOFTWARE_NAMES = ['database', 'sql server']
SQL_SERVER_FEATURES = [
    'sql server analysis services',
    'sql server azure connected services',
    'sql server data quality services',
    'sql server database engine services',
    'sql server integration services',
    'sql server master data services',
    'sql server reporting services',
]

# Bounds the size of the queries and their results when fetching the related objects of many models
BATCH_SIZE = 5000


# %%
def get_related_bulk(models: list[Record], path: str, **filters) -> dict[str, list[Record]]:
    """Get the objects related to each model via the path in batches, mapped by the model `_id`."""
    related = {}
    for start in range(0, len(models), BATCH_SIZE):
        related.update(db.get_related_bulk(models[start : start + BATCH_SIZE], path, **filters))
    return related


def count_related(models: list[Record], path: str, **filters) -> dict[Record, int]:
    """Count the distinct objects related to each model via the path, matching the filters."""
    counts = {}
    for start in range(0, len(models), BATCH_SIZE):
        batch = models[start : start + BATCH_SIZE]
        related = db.get_related_bulk(batch, path, **filters)
        for model in batch:
            counts[model] = len(related.get(model._id, []))
    return counts


def vmware_virtual_configurations(machines: list[Record]) -> dict[str, list[list[Record]]]:
    """Get the virtual configurations of each VMware software component on each machine.

    Returns:
        A mapping of the machine `_id` to a list with the virtual configurations of each VMware software
        component on the machine.

    """
    software_per_machine = get_related_bulk(
        machines,
        paths.ConsolidatedAbstractMachine.to_software_component,
        publisher='vmware',
    )
    software_components = list({software for related in software_per_machine.values() for software in related})
    configurations_per_software = get_related_bulk(
        software_components,
        paths.ConsolidatedSoftwareComponent.to_virtual_configuration,
    )
    return {
        machine_id: [configurations_per_software.get(software._id, []) for software in software_components]
        for machine_id, software_components in software_per_machine.items()
    }


def count_vmware_virtual_configurations(
    machines: list[Record],
    field: str,
    configurations_per_machine: dict[str, list[list[Record]]] | None = None,
) -> dict[Record, int]:
    """Count the virtual configurations with a value for the field, of the VMware software components on each machine.

    Optionally provide the configurations per machine as fetched by `vmware_virtual_configurations`, so they
    can be shared between checks.

    """
    if configurations_per_machine is None:
        configurations_per_machine = vmware_virtual_configurations(machines)

    return {
        machine: sum(
            getattr(configuration, field) is not None
            for configurations in configurations_per_machine.get(machine._id, [])
            for configuration in configurations
        )
        for machine in machines
    }


def vmware_hosts(machines: list[Record] | None = None) -> list[infrastructure.ConsolidatedAbstractMachine]:
    """Get the machines on a physical machine, optionally provide all machines to select the hosts from."""
    hosts = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{paths.ConsolidatedAbstractMachine.to_physical_machine: True},
    )
    if machines is None:
        return hosts

    host_ids = {host._id for host in hosts}
    return [machine for machine in machines if machine._id in host_ids]


def counts_above_one(counts: dict[Record, int], object_key: str, count_key: str) -> list[dict]:
    return [{object_key: model.dict(), count_key: count} for model, count in counts.items() if count > 1]


# %%
def check_abstract_machine_single_operating_system(machines=None):
    """Check that an abstract_machine has only one software_component for the operating system."""
    counts = count_related(
        db.all(infrastructure.ConsolidatedAbstractMachine) if machines is None else machines,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    return counts_above_one(counts, 'infrastructure_abstract_machine', 'infrastructure_software_component_count')


# %%
def check_abstract_machine_only_compatible_types():
    """Check that an abstract_machine has not been identified as incompatible types, as defined by COMPATIBLE_TYPES."""
    all_machine_types = get_all_machine_types()
    return {
        machine._id: {
            'all_machine_types': machine_types,
            'incompatible_machine_type_pairs': COMPATIBLE_TYPES.get_incompatible_type_pairs(machine_types),
        }
        for machine, machine_types in all_machine_types.items()
        if not COMPATIBLE_TYPES.machine_types_are_compatible(set(machine_types))
    }


# %%
def check_pluggable_database_contained_by_multiple_databases():
    """Check that a database is not contained by more than one database."""
    counts = count_related(
        db.all(infrastructure.ConsolidatedDatabase),
        paths.ConsolidatedDatabase.to_container_database,
    )
    return counts_above_one(counts, 'infrastructure_database', 'infrastructure_database_count')


# %%
def check_db_instance_single_database():
    """Check that a db_instance does not have more than one databases connected to it."""
    counts = count_related(db.all(infrastructure.ConsolidatedDbInstance), paths.ConsolidatedDbInstance.to_database)
    return counts_above_one(counts, 'infrastructure_db_instance', 'infrastructure_database_count')


# %%
def check_db_instance_single_software_component():
    """Check that a db_instance has exactly one database SoftwareComponent (Oracle and Microsoft).

    SQL Server features (e.g. reporting or integration services) are secondary components: they can be
    installed next to the engine or on their own, so any number of them is accepted. A db_instance is only bad
    when it has more than one primary component, or no database component at all.
    """
    db_instances = db.all(infrastructure.ConsolidatedDbInstance)
    software_per_instance = get_related_bulk(
        db_instances,
        paths.ConsolidatedDbInstance.to_software_component,
        type=SoftwareComponentType.DATABASE,
        name__in=[*PRIMARY_DATABASE_SOFTWARE_NAMES, *SQL_SERVER_FEATURES],
    )
    bad_instances = []
    for db_instance in db_instances:
        software_components = software_per_instance.get(db_instance._id, [])
        primary_count = sum(component.name in PRIMARY_DATABASE_SOFTWARE_NAMES for component in software_components)
        if primary_count > 1 or not software_components:
            bad_instances.append(db_instance.dict())
    return bad_instances


# %%
def check_vmware_host_clusters(hosts=None, configurations_per_machine=None):
    """Check that a VMware host is not in multiple clusters."""
    counts = count_vmware_virtual_configurations(
        vmware_hosts() if hosts is None else hosts,
        'cluster_name',
        configurations_per_machine,
    )
    return counts_above_one(counts, 'infrastructure_abstract_machine', 'infrastructure_virtual_configuration_count')


# %%
def check_vmware_host_datacenters(hosts=None, configurations_per_machine=None):
    """Check that a VMware host is not in multiple datacenters."""
    counts = count_vmware_virtual_configurations(
        vmware_hosts() if hosts is None else hosts,
        'datacenter_name',
        configurations_per_machine,
    )
    return counts_above_one(counts, 'infrastructure_abstract_machine', 'infrastructure_virtual_configuration_count')


# %%
def check_vmware_abstract_machine_clusters(machines=None, configurations_per_machine=None):
    """Check that a vmware abstract_machine is not in multiple clusters."""
    counts = count_vmware_virtual_configurations(
        db.all(infrastructure.ConsolidatedAbstractMachine) if machines is None else machines,
        'cluster_name',
        configurations_per_machine,
    )
    return counts_above_one(counts, 'infrastructure_abstract_machine', 'infrastructure_virtual_configuration_count')


# %%
def check_vmware_abstract_machine_datacenters(machines=None, configurations_per_machine=None):
    """Check that a vmware abstract_machine is not in multiple datacenters."""
    counts = count_vmware_virtual_configurations(
        db.all(infrastructure.ConsolidatedAbstractMachine) if machines is None else machines,
        'datacenter_name',
        configurations_per_machine,
    )
    return counts_above_one(counts, 'infrastructure_abstract_machine', 'infrastructure_virtual_configuration_count')


# %%
def check_virtual_configuration_standalones():
    """Check that a virtual_configuration which has cluster name is not marked as standalone."""
    conflicted_virtual_configurations = db.filter(
        infrastructure.ConsolidatedVirtualConfiguration,
        standalone_host=True,
        cluster_name__ne=None,
    )

    return conflicted_virtual_configurations


# %%
def check_abandoned_relations():
    """Check for relations pointing either from or to consolidated objects which do not exist."""
    issues = []
    for relation_model in relations.model_list:
        issues.extend(db.run_aql(aql.abandoned_relations(relation_model, 'consolidated_')))

    return issues


# %%
def check_orphaned_tags():
    """Check for ConsolidatedTag records that have no AppliesTo relations."""
    return db.filter(tag.ConsolidatedTag, **{paths.ConsolidatedTag.to_tagged_records: False})


# %%
def check_conflicting_provided_business_unit_tags():
    """Check for Records with BU tags from provided sources where the Tag values are conflicting."""
    path_to_tagged_records = paths.ConsolidatedTag.to_tagged_records
    # Get all "business_unit" ConsolidatedTags from provided sources
    # Include the tagged records and other tags applied to those records
    provided_tags = db.filter(
        tag.ConsolidatedTag,
        key='business_unit',
        provided=True,
        select_related=[
            path_to_tagged_records,
        ],
    )

    # Records tagged by more than one of the tags, instead of comparing each pair of tags
    tags_per_record = defaultdict(set)
    for provided_tag in provided_tags:
        for tagged_record in provided_tag._related[path_to_tagged_records]:
            tags_per_record[tagged_record].add(provided_tag)

    return {tagged_record: tags for tagged_record, tags in tags_per_record.items() if len(tags) > 1}


def check_conflicting_db_feature_usage():
    conflicting_db_features = db.filter_iter(
        infrastructure.ConsolidatedDbFeature,
        _conflicts__any='used',
    )

    return [
        f'Feature `{db_feature.name}` - {db_feature._id} has a conflict on the usage result as shown '
        'in the different sources proving it.'
        for db_feature in conflicting_db_features
    ]


def check_conflicting_in_memory_feature_usage():
    path_from_db_feature_to_db_instance_non_mt = paths.ConsolidatedDbFeatureSanity.to_db_instance_non_mt
    path_from_db_feature_to_db_instance_mt = paths.ConsolidatedDbFeatureSanity.to_db_instance_mt
    path_from_db_instance_to_software_component = paths.ConsolidatedDbInstance.to_software_component
    path_from_db_instance_to_abstract_machine = paths.ConsolidatedDbInstance.to_abstract_machine

    features_with_conflict = db.filter_iter(
        infrastructure.ConsolidatedDbFeature,
        name='Oracle In-Memory Column Store',
        _conflicts__any='used',
        select_related=[
            path_from_db_feature_to_db_instance_non_mt,
            path_from_db_feature_to_db_instance_mt,
        ],
    )

    messages = set()
    instances = {}

    for feature in features_with_conflict:
        if feature._related[path_from_db_feature_to_db_instance_non_mt]:
            instance = feature._related[path_from_db_feature_to_db_instance_non_mt][0]
        elif feature._related[path_from_db_feature_to_db_instance_mt]:
            instance = feature._related[path_from_db_feature_to_db_instance_mt][0]
        else:
            messages.add(f'Feature `{feature.name}` - {feature._id} has no link to a database instance.')
            continue
        instances[instance._id] = instance

    # Fetch the related objects of all instances at once, instead of per instance
    software_components = get_related_bulk(list(instances.values()), path_from_db_instance_to_software_component)
    abstract_machines = get_related_bulk(list(instances.values()), path_from_db_instance_to_abstract_machine)
    for instance in instances.values():
        software_component = get_one(software_components.get(instance._id, []), instance)
        abstract_machine = get_one(abstract_machines.get(instance._id, []), instance)
        messages.add(
            f'Instance `{instance.name}` - {instance._id} from machine `{abstract_machine.name}`'
            f' - {abstract_machine._id} has conflicting usage of Oracle In-Memory Column Store;'
            f' the database software version is {software_component.version}',
        )

    return messages


def get_one(related: list[Record], model: Record) -> Record:
    """Get the only related object, raising the same errors as `db.get_one_related`."""
    if not related:
        raise ObjectDoesNotExist(
            f"Did not find any objects related to '{model._id}' for the given path and filters",
            model_class=None,
        )
    if len(related) > 1:
        raise MultipleObjectsReturned(
            f"Found multiple objects related to '{model._id}' matching the path and filters",
            model_class=related[0].__class__,
        )
    return related[0]


# %%
def check_conflicting_display_name_entra_id_user():
    """Check for EntraIdAccount records with conflicting display_name."""
    records_with_conflicting_display_name = db.filter(
        infrastructure.ConsolidatedEntraIdAccount,
        _conflicts__any='display_name',
    )

    return records_with_conflicting_display_name


# %%
def check_entra_id_account_proven_by_singles():
    """Ensure EntraIdAccount is proven by only a single record of a certain type."""
    raw_data_model_classes = [
        microsoft.MailboxUsage,
        microsoft.O365ActiveUser,
        microsoft.OnedriveUsageAccount,
        microsoft.ProjectActivityUser,
        microsoft.ProplusUsageUser,
        microsoft.VisioUsage,
    ]
    proven_by_multiple_of_type = {}

    for model_class in raw_data_model_classes:
        path_to_raw_data = paths.raw_proves_from(model_class)
        entra_id_accounts = db.filter_iter(
            infrastructure.ConsolidatedEntraIdAccount,
            select_related=[path_to_raw_data],
            **{path_to_raw_data: True},
        )
        records_with_more_than_one_related_object = [
            entra_id_account
            for entra_id_account in entra_id_accounts
            if len(entra_id_account._related[path_to_raw_data]) > 1
        ]

        if records_with_more_than_one_related_object:
            proven_by_multiple_of_type[model_class.__table__] = records_with_more_than_one_related_object

    return proven_by_multiple_of_type


# %%
def check_entra_id_account_used_by_single_individual():
    """Ensure EntraIdAccount is used by a single individual."""
    path_to_individual = paths.ConsolidatedEntraIdAccount.to_individual
    entra_id_accounts = db.filter_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[path_to_individual],
        **{path_to_individual: True},
    )
    accounts_used_by_multiple_individuals = [
        entra_id_account
        for entra_id_account in entra_id_accounts
        if len(entra_id_account._related[path_to_individual]) != 1
    ]
    return accounts_used_by_multiple_individuals


# %%
def sanity_check(results):
    if results:
        return {'sane': False, 'issues': results}
    else:
        return {'sane': True}


# %%
def run(*args):
    # Shared by several checks, so fetched only once
    machines = db.all(infrastructure.ConsolidatedAbstractMachine)
    hosts = vmware_hosts(machines)
    configurations_per_machine = vmware_virtual_configurations(machines)

    sanity_checks = {
        'abstract_machine_single_operating_system': sanity_check(
            check_abstract_machine_single_operating_system(machines),
        ),
        'abstract_machine_only_compatible_types': sanity_check(check_abstract_machine_only_compatible_types()),
        'pluggable_database_contained_by_multiple_databases': sanity_check(
            check_pluggable_database_contained_by_multiple_databases(),
        ),
        'db_instance_single_database': sanity_check(check_db_instance_single_database()),
        'db_instance_single_software_component': sanity_check(check_db_instance_single_software_component()),
        'vmware_host_clusters': sanity_check(check_vmware_host_clusters(hosts, configurations_per_machine)),
        'vmware_host_datacenters': sanity_check(check_vmware_host_datacenters(hosts, configurations_per_machine)),
        'vmware_abstract_machine_clusters': sanity_check(
            check_vmware_abstract_machine_clusters(machines, configurations_per_machine),
        ),
        'vmware_abstract_machine_datacenters': sanity_check(
            check_vmware_abstract_machine_datacenters(machines, configurations_per_machine),
        ),
        'virtual_configuration_standalones': sanity_check(check_virtual_configuration_standalones()),
        'abandoned_relations': sanity_check(check_abandoned_relations()),
        'orphaned_tags': sanity_check(check_orphaned_tags()),
        'conflicting_provided_business_unit_tags': sanity_check(check_conflicting_provided_business_unit_tags()),
        'conflicting_display_name_entra_id_user': sanity_check(check_conflicting_display_name_entra_id_user()),
        'entra_id_account_proven_by_singles': sanity_check(check_entra_id_account_proven_by_singles()),
        'entra_id_account_used_by_single_individual': sanity_check(check_entra_id_account_used_by_single_individual()),
        'conflicting_db_feature_usage': sanity_check(check_conflicting_db_feature_usage()),
        'conflicting_in_memory_feature_usage': sanity_check(check_conflicting_in_memory_feature_usage()),
        # TODO: implement sanity checks for Web Components and Online Components M365 analysis
    }

    failure_count = sum(1 for value in sanity_checks.values() if not value['sane'])
    if failure_count:
        report_result(count=failure_count, status=Impact.ERROR, message=f'{failure_count} sanity check(s) failed')

    return {'consolidation_sanity': sanity_checks}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
