# %%
import logging

from zae_data_models import infrastructure, oracle_db, provided
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from identification.utils import create_machine_type_map
from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

logger = logging.getLogger('zae')

# %%
INPUT = ['identification']
OUTPUT = ['file~5_db_option_details.xlsx']

# %%
# If you want to include additional sources, then include them in this list.
INCLUDED_SOURCES = (
    oracle_db.GvInstance,
    oracle_db.GvParameter,
    oracle_db.DbaTables,
    oracle_db.DbaSqlset,
    oracle_db.DbaUsers,
    oracle_db.DbaAws,
    oracle_db.SdoGeomMetadataTable,
    oracle_db.DbaLobPartitions,
    oracle_db.DbaLobs,
    oracle_db.DbaDvRealm,
    oracle_db.DbaTabPartitions,
    oracle_db.DbaIndexes,
)

# %%
path_to_unconsolidated = paths.TO_UNCONSOLIDATED

path_to_software = paths.ConsolidatedAbstractMachine.to_software_component

path_to_db_instance = paths.ConsolidatedSoftwareComponent.to_db_instance
path_to_db_features = paths.ConsolidatedDbInstance.to_in_mem_feature_non_mt
path_to_connected_databases = paths.ConsolidatedDbInstance.to_database
path_to_pluggable_databases = paths.ConsolidatedDatabase.to_pluggable_database
path_from_database_to_db_features = paths.ConsolidatedDatabase.to_db_feature

path_to_oem_features = paths.ConsolidatedDbInstance.to_oem_features
path_to_provided_db_completeness = paths.ConsolidatedDbInstance.to_database_completeness

path_to_product = paths.TO_COVERING_SOFTWARE_PRODUCT
path_to_related_system = paths.TO_USED_FROM
path_to_source = paths.TO_RAW_DATA
path_to_evidence_files = paths.TO_EVIDENCE_FILES_FROM_RAW_DATA
path_to_host_machine = paths.ConsolidatedDbInstance.to_abstract_machine
path_to_tag = paths.TO_TAG


# %%
def get_source_lines(sources):
    source_lines = []

    for source in sources:
        evidence_file_names = {evidence_file.name for evidence_file in source._related[path_to_evidence_files]}
        source_values = source.json(include=source.model_public_fields()).removeprefix('{').removesuffix('}')
        source_option_details_lines = get_source_option_details_lines(source)

        source_lines.append(
            {
                'data': [
                    ReportGroup(
                        'Source Details',
                        ReportField('Source', value=source.__table__),
                        ReportField('Source Values', value=source_values),
                        ReportField('Evidence File', value='; '.join(sorted(evidence_file_names))),
                    ),
                    *source_option_details_lines,
                ],
            },
        )

    return source_lines


# %%
def get_source_option_details_lines(source):
    """Get option/pack details lines for a given source."""
    match source:
        case oracle_db.DbaFeatureUsageStatistics():
            return [
                ReportGroup(
                    'Option/Pack Details',
                    ReportGroup(
                        oracle_db.DbaFeatureUsageStatistics().__class__.__name__,
                        ReportField('DETECTED_USAGES', source, 'detected_usages'),
                        ReportField('TOTAL_SAMPLES', source, 'total_samples'),
                        ReportField('CURRENTLY_USED', source, 'currently_used'),
                        ReportField('FIRST_USAGE_DATE', source, 'first_usage_date'),
                        ReportField('LAST_USAGE_DATE', source, 'last_usage_date'),
                        ReportField('LAST_SAMPLE_DATE', source, 'last_sample_date'),
                    ),
                ),
            ]
        case oracle_db.VOption():
            return [
                ReportGroup(
                    'Option/Pack Details',
                    ReportGroup(
                        oracle_db.VOption().__class__.__name__,
                        ReportField('Feature Name', source, 'parameter'),
                        ReportField('Installed', source, 'value'),
                    ),
                ),
            ]
        case oracle_db.DbaObjects():
            return [
                ReportGroup(
                    'Option/Pack Details',
                    ReportGroup(
                        oracle_db.DbaObjects().__class__.__name__,
                        ReportField('Object Name', source, 'object_name'),
                        ReportField('Object Type', source, 'object_type'),
                        ReportField('Owner', source, 'owner'),
                        ReportField('Subobject Name', source, 'subobject_name'),
                        ReportField('Created', source, 'created'),
                        ReportField('Last DDL Time', source, 'last_ddl_time'),
                    ),
                ),
            ]
        case oracle_db.DbaRecyclebin():
            return [
                ReportGroup(
                    'Option/Pack Details',
                    ReportGroup(
                        oracle_db.DbaRecyclebin().__class__.__name__,
                        ReportField('OWNER', source, 'owner'),
                        ReportField('ORIGINAL_NAME', source, 'original_name'),
                        ReportField('OBJECT_NAME', source, 'object_name'),
                        ReportField('TYPE', source, 'type'),
                        ReportField('CREATETIME', source, 'createtime'),
                        ReportField('DROPTIME', source, 'droptime'),
                        ReportField('SPACE', source, 'space'),
                        ReportField('CAN_UNDROP', source, 'can_undrop'),
                    ),
                ),
            ]
        case _:
            if not isinstance(source, INCLUDED_SOURCES):
                return []

            return [
                ReportGroup(
                    'Option/Pack Details',
                    ReportGroup(
                        source.__class__.__name__,
                        *(ReportField(field, source, field) for field in source.model_public_fields()),
                    ),
                ),
            ]


# %%
def get_db_feature_lines(feature, sources):
    related_products = db.get_related_iter(feature, path_to_product)

    if not related_products:
        related_products = [None]

    if isinstance(feature, infrastructure.ConsolidatedDbFeature):
        related_systems = db.get_related(feature, path_to_related_system)
    else:
        related_systems = []

    used_values = {True: 'TRUE', False: 'FALSE', None: ''}

    feature_sub_lines = get_source_lines(sources)

    software_sub_lines = []
    for product in related_products:
        # In case of unresolved conflict on last_observation_date get latest among the unconsolidated features
        if feature.last_observation_date is None and 'last_observation_date' in feature._conflicts:
            last_observations = [
                unconsolidated_feature.last_observation_date
                for unconsolidated_feature in db.get_related_iter(feature, path_to_unconsolidated)
                if unconsolidated_feature.last_observation_date
            ]
            last_observation = next(iter(sorted(last_observations, reverse=True)), None)
        else:
            last_observation = feature.last_observation_date

        related_names = {related_system.name for related_system in related_systems if related_system.name}
        related_publishers = {
            related_system.publisher for related_system in related_systems if getattr(related_system, 'publisher', None)
        }
        related_versions = {
            related_system.versions for related_system in related_systems if getattr(related_system, 'versions', None)
        }

        software_sub_lines.append(
            {
                'data': [
                    ReportGroup(
                        'Features',
                        ReportField('Licensable Feature', feature, 'name'),
                        ReportField('Used', feature, 'used', value=used_values[feature.used]),
                        ReportField(
                            'Feature Last Observation Date',
                            feature,
                            'last_observation_date',
                            value=last_observation.strftime('%Y-%m-%d %H:%M:%S') if last_observation else None,
                        ),
                        ReportField('Feature reliability', feature, '_reliability'),
                    ),
                    ReportGroup(
                        'Related System',
                        ReportField('Name', value=', '.join(sorted(related_names))),
                        ReportField('Publisher', value=', '.join(sorted(related_publishers))),
                        ReportField('Version', value=', '.join(sorted(related_versions))),
                    ),
                    ReportGroup(
                        'Option/Pack Details',
                        ReportField('Option/Pack Name', value=product.name if product else 'N/A'),
                    ),
                ],
                'children': feature_sub_lines,
            },
        )

    return software_sub_lines


# %%
def get_db_feature_lines_with_sources(db_instance, database, features):
    feature_lines = []
    if features:
        try:
            sources_by_feature = db.get_related_bulk(
                features,
                path_to_source,
                select_related=[path_to_evidence_files],
            )
        except AttributeError:
            logger.warning(
                'db.get_related_bulk is not available on this taskrunner version which may cause performance issues with very large datasets. Consider updating taskrunner to use the optimized version.',
            )
            sources_by_feature = None

        for feature in features:
            if sources_by_feature is not None:
                sources = sources_by_feature.get(feature._id, [])
            else:
                sources = list(db.get_related_iter(feature, path_to_source, select_related=[path_to_evidence_files]))
            feature_lines.extend(get_db_feature_lines(feature, sources=sources))
    else:
        sources = db.get_related_iter(
            database or db_instance,
            path_to_source,
            select_related=[path_to_evidence_files],
        )
        feature_lines = get_source_lines(sources)

    return feature_lines


# %%
def get_database_lines(db_instance):
    try:
        database = db.get_one_related(
            db_instance,
            path_to_connected_databases,
            select_related=[
                path_to_pluggable_databases,
            ],
        )
    except ObjectDoesNotExist:
        database = None

    database_lines = []

    if database and database._related[path_to_pluggable_databases]:
        bu_tags = db.get_related(
            database,
            path_to_tag,
            key='business_unit',
        )
        # Show lines for the pluggable databases
        for pluggable_database in database._related[path_to_pluggable_databases]:
            if pluggable_database.name == 'pdb$seed':
                continue

            features = [
                *db.get_related(pluggable_database, path_from_database_to_db_features),
                *db_instance._related[path_to_oem_features],
            ]

            feature_lines = get_db_feature_lines_with_sources(db_instance, pluggable_database, features)

            database_lines.append(
                {
                    'data': [
                        ReportField(
                            'Business Unit',
                            value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                        ),
                        ReportGroup(
                            'Software',
                            ReportField('Instance Name', pluggable_database, 'name'),
                            ReportField('Container Name', db_instance, 'name'),
                        ),
                    ],
                    'children': feature_lines,
                },
            )

    else:
        bu_tags = db.get_related(
            db_instance,
            path_to_tag,
            key='business_unit',
        )
        features = [
            *db_instance._related[path_to_db_features],
            *db_instance._related[path_to_oem_features],
        ]

        feature_lines = get_db_feature_lines_with_sources(db_instance, database, features)

        database_lines.append(
            {
                'data': [
                    ReportField('Business Unit', value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags))),
                    ReportGroup(
                        'Software',
                        ReportField('Instance Name', db_instance, 'name'),
                    ),
                ],
                'children': feature_lines,
            },
        )

    return database_lines


# %%
def get_software_component_lines(software_component):
    software_component_lines = []
    provided_db_completeness = None
    db_instances = db.get_related_iter(
        software_component,
        path_to_db_instance,
        select_related=[path_to_db_features, path_to_oem_features],
    )

    for db_instance in db_instances:
        instance_host_machine = db.get_one_related(db_instance, path_to_host_machine)
        try:
            provided_db_completeness = db.get_one_related(
                db_instance,
                path_to_provided_db_completeness,
                instance=db_instance.name,
                machine_name=getattr(instance_host_machine, get_machine_name_field(instance_host_machine)),
            )
        except ObjectDoesNotExist:
            provided_db_completeness = None

        except MultipleObjectsReturned:
            raise MultipleObjectsReturned(
                f'Multiple lines from db_completeness proving {instance_host_machine._id}',
                provided.DatabaseCompleteness,
            )

        database_lines = get_database_lines(db_instance)
        software_component_lines.append(
            {
                'data': [
                    ReportGroup(
                        'Software',
                        ReportField('DB Edition', software_component, 'edition'),
                        ReportField('DB Version', software_component, 'version'),
                    ),
                ],
                'children': database_lines,
            },
        )

    return software_component_lines, provided_db_completeness


# %%
def get_abstract_machine_lines(machine, machine_type):
    software_components = db.get_related_iter(machine, path_to_software, type=SoftwareComponentType.DATABASE)
    abstract_machine_lines = []
    machine_sub_lines = []
    provided_db_completeness = None

    for software_component in software_components:
        software_component_lines, provided_db_completeness = get_software_component_lines(software_component)
        machine_sub_lines.extend(software_component_lines)

    if machine_sub_lines:
        environment = getattr(provided_db_completeness, 'env', None)
        if not environment:
            environment = next(
                (tag.value for tag in machine._related[path_to_tag] if tag.key == 'env'),
                None,
            )
        abstract_machine_lines.append(
            {
                'data': [
                    ReportField('Machine', machine, get_machine_name_field(machine)),
                    ReportField('Domain Name', machine, 'domain_name'),
                    ReportField('Machine Type', value=machine_type[machine]),
                    ReportField('Environment Designation', value=environment),
                ],
                'children': machine_sub_lines,
            },
        )

    return abstract_machine_lines


def get_source_specific_headers():
    """Generate headers for included sources."""
    return (
        ReportGroup(
            source().__class__.__name__,
            *(ReportField(field, auto_hide=True) for field in source.model_public_fields()),
        )
        for source in INCLUDED_SOURCES
    )


# %%
def get_database_configuration_view():
    machine_type = create_machine_type_map()
    lines = []
    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine, select_related=[path_to_tag]):
        lines.extend(get_abstract_machine_lines(machine, machine_type))

    header = [
        ReportField('Machine'),
        ReportField('Domain Name'),
        ReportField('Machine Type'),
        ReportField('Environment Designation'),
        ReportField('Business Unit'),
        ReportGroup(
            'Software',
            ReportField('DB Edition'),
            ReportField('DB Version'),
            ReportField('Instance Name'),
            ReportField('Container Name'),
        ),
        ReportGroup(
            'Features',
            ReportField('Licensable Feature'),
            ReportField('Used'),
            ReportField('Feature Last Observation Date'),
            ReportField('Feature reliability'),
        ),
        ReportGroup(
            'Related System',
            ReportField('Publisher'),
            ReportField('Name'),
            ReportField('Version'),
        ),
        ReportGroup(
            'Option/Pack Details',
            ReportField('Option/Pack Name'),
            ReportGroup(
                oracle_db.VOption().__class__.__name__,
                ReportField('Feature Name', auto_hide=True),
                ReportField('Installed', auto_hide=True),
            ),
            ReportGroup(
                oracle_db.DbaFeatureUsageStatistics().__class__.__name__,
                ReportField('DETECTED_USAGES', auto_hide=True),
                ReportField('TOTAL_SAMPLES', auto_hide=True),
                ReportField('CURRENTLY_USED', auto_hide=True),
                ReportField('FIRST_USAGE_DATE', auto_hide=True),
                ReportField('LAST_USAGE_DATE', auto_hide=True),
                ReportField('LAST_SAMPLE_DATE', auto_hide=True),
            ),
            ReportGroup(
                oracle_db.DbaObjects().__class__.__name__,
                ReportField('Object Name', auto_hide=True),
                ReportField('Object Type', auto_hide=True),
                ReportField('Owner', auto_hide=True),
                ReportField('Subobject Name', auto_hide=True),
                ReportField('Created', auto_hide=True),
                ReportField('Last DDL Time', auto_hide=True),
            ),
            ReportGroup(
                oracle_db.DbaRecyclebin().__class__.__name__,
                ReportField('OWNER', auto_hide=True),
                ReportField('ORIGINAL_NAME', auto_hide=True),
                ReportField('OBJECT_NAME', auto_hide=True),
                ReportField('TYPE', auto_hide=True),
                ReportField('CREATETIME', auto_hide=True),
                ReportField('DROPTIME', auto_hide=True),
                ReportField('SPACE', auto_hide=True),
                ReportField('CAN_UNDROP', auto_hide=True),
            ),
            *get_source_specific_headers(),
        ),
        ReportGroup(
            'Source Details',
            ReportField('Source'),
            ReportField('Source Values'),
            ReportField('Evidence File'),
        ),
    ]

    return {'data': lines, 'header': header}


# %%
def generate_database_configuration_report():
    with ExcelReport('5_db_option_details.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_database_configuration_view(),
            name='Database Configuration',
        )


# %%
def run(*args):
    generate_database_configuration_report()
    return {'file~5_db_option_details.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
