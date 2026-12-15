# %%
"""These consolidations exist to enforce cardinality of relations.

For some relations we know if they should be one-to-many, many-to-one, or one-to-one.
These cardinality rules are not enforced while objects are created, but have to be
enforced via these consolidation rules.

This catalog enforces each rule only once and therefor may have to be applied multiple
times to ensure all relations are fully resolved.

"""

from zae_data_models import FROM, TO, infrastructure, relations, tangible

from shared import consolidated_paths as paths

ONE_TO_MANY = [
    (infrastructure.ConsolidatedDatabase, relations.IsConnected, infrastructure.ConsolidatedDbInstance),
    (infrastructure.ConsolidatedDatabase, relations.Contains, infrastructure.ConsolidatedDatabase),
    # (infrastructure.ConsolidatedDbFeature, relations.Uses, infrastructure.ConsolidatedDbFeature),
    # (infrastructure.ConsolidatedOemFeature, relations.Manages, infrastructure.ConsolidatedDbInstance),
    (infrastructure.ConsolidatedSapSystem, relations.Has, infrastructure.ConsolidatedSapInstance),
    (infrastructure.ConsolidatedSapInstance, relations.Creates, infrastructure.ConsolidatedSapUsage),
    (infrastructure.ConsolidatedSapUser, relations.Has, infrastructure.ConsolidatedSapAuthorization),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedDbInstance),
    (
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
    ),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedIasInstance),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedOemFeature),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedWblDomain),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedWblInstance),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Manages, infrastructure.ConsolidatedDbInstance),
    (infrastructure.ConsolidatedSoftwareComponent, relations.Manages, infrastructure.ConsolidatedLdomConfiguration),
    (infrastructure.ConsolidatedSoftwareComponent, relations.Manages, infrastructure.ConsolidatedVirtualConfiguration),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Manages, infrastructure.ConsolidatedPsetConfiguration),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Manages, infrastructure.ConsolidatedZoneConfiguration),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Uses, infrastructure.ConsolidatedDatabase),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Uses, infrastructure.ConsolidatedDbFeature),
    # (infrastructure.ConsolidatedSoftwareComponent, relations.Uses, infrastructure.ConsolidatedSoftwareComponent),
    (infrastructure.ConsolidatedVirtualConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedEbsUser, relations.Has, infrastructure.ConsolidatedEbsAuthorization),
    (infrastructure.ConsolidatedEbsUser, relations.Creates, infrastructure.ConsolidatedEbsLogin),
]

MANY_TO_ONE = [
    (infrastructure.ConsolidatedAbstractMachine, relations.IsOn, tangible.ConsolidatedPhysicalMachine),
    (infrastructure.ConsolidatedCpuPoolConfiguration, relations.RefersTo, tangible.ConsolidatedPhysicalMachine),
    # (infrastructure.ConsolidatedDbFeature, relations.BelongsTo, infrastructure.ConsolidatedDatabase),
    (infrastructure.ConsolidatedLparConfiguration, relations.PointsTo, infrastructure.ConsolidatedCpuPoolConfiguration),
    (infrastructure.ConsolidatedSapRole, relations.IsDefinedIn, infrastructure.ConsolidatedSapInstance),
    (infrastructure.ConsolidatedSapUser, relations.IsAuthorizedToUse, infrastructure.ConsolidatedSapInstance),
    (infrastructure.ConsolidatedSapUsage, relations.Accesses, infrastructure.ConsolidatedSapEngine),
    (infrastructure.ConsolidatedSoftwareComponent, relations.IsOn, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedSoftwareComponent, relations.Has, infrastructure.ConsolidatedVirtualConfiguration),
    (
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.IsA,
        infrastructure.ConsolidatedVirtualConfiguration,
    ),
    (infrastructure.ConsolidatedHypervConfiguration, relations.IsA, infrastructure.ConsolidatedVirtualConfiguration),
    (infrastructure.ConsolidatedWparConfiguration, relations.PointsTo, infrastructure.ConsolidatedCpuPoolConfiguration),
    (
        infrastructure.ConsolidatedZoneConfiguration,
        relations.PointsTo,
        infrastructure.ConsolidatedZonePoolConfiguration,
    ),
    (
        infrastructure.ConsolidatedGenericVirtualConfiguration,
        relations.IsA,
        infrastructure.ConsolidatedVirtualConfiguration,
    ),
]

ONE_TO_ONE = [
    (infrastructure.ConsolidatedCloudConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (
        infrastructure.ConsolidatedHvmVirtualConfiguration,
        relations.IsA,
        infrastructure.ConsolidatedVirtualConfiguration,
    ),
    (infrastructure.ConsolidatedIvmConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedKvmConfiguration, relations.IsA, infrastructure.ConsolidatedVirtualConfiguration),
    (infrastructure.ConsolidatedLdomConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedLparConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedNparConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedOvmConfiguration, relations.IsA, infrastructure.ConsolidatedVirtualConfiguration),
    (infrastructure.ConsolidatedHypervConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedVparConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedWparConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (infrastructure.ConsolidatedZoneConfiguration, relations.RefersTo, infrastructure.ConsolidatedAbstractMachine),
    (
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.RefersTo,
        infrastructure.ConsolidatedAbstractMachine,
    ),
    (
        infrastructure.ConsolidatedZonePoolConfiguration,
        relations.PointsTo,
        infrastructure.ConsolidatedPsetConfiguration,
    ),
    (tangible.ConsolidatedPhysicalMachine, relations.Contains, tangible.ConsolidatedCpu),
    (tangible.ConsolidatedPhysicalMachine, relations.Has, infrastructure.ConsolidatedPhysicalConfiguration),
    (
        infrastructure.ConsolidatedGenericVirtualConfiguration,
        relations.RefersTo,
        infrastructure.ConsolidatedAbstractMachine,
    ),
]


def get_catalog(ordinal):
    return [
        {
            'name': f'Enforce cardinality {ordinal} pass',
            'subsections': [
                {
                    'name': 'Enforce 1-M relations',
                    'subsections': [
                        {
                            'name': f'{from_model.__name__} {relation.__name__} {to_model.__name__} - 1-M',
                            'allow_conflicting_machine_types': True,
                            'model_class': from_model,
                            'group_by_related': {paths.related(relation, TO, to_model): {'_fields': ['_id']}},
                        }
                        for from_model, relation, to_model in ONE_TO_MANY
                    ],
                },
                {
                    'name': 'Enforce M-1 relations',
                    'subsections': [
                        {
                            'name': f'{from_model.__name__} {relation.__name__} {to_model.__name__} - M-1 - reverse',
                            'allow_conflicting_machine_types': True,
                            'model_class': to_model,
                            'group_by_related': {paths.related(relation, FROM, from_model): {'_fields': ['_id']}},
                        }
                        for from_model, relation, to_model in MANY_TO_ONE
                    ],
                },
                {
                    'name': 'Enforce 1-1 relations',
                    'subsections': [
                        section
                        for from_model, relation, to_model in ONE_TO_ONE
                        for section in (
                            {
                                'name': f'{from_model.__name__} {relation.__name__} {to_model.__name__} - 1-1',
                                'allow_conflicting_machine_types': True,
                                'model_class': from_model,
                                'group_by_related': {paths.related(relation, TO, to_model): {'_fields': ['_id']}},
                            },
                            {
                                'name': f'{from_model.__name__} {relation.__name__} {to_model.__name__} - 1-1 - reverse',
                                'allow_conflicting_machine_types': True,
                                'model_class': to_model,
                                'group_by_related': {paths.related(relation, FROM, from_model): {'_fields': ['_id']}},
                            },
                        )
                    ],
                },
            ],
        },
    ]
