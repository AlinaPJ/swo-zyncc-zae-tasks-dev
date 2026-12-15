# %%
from zae_data_models import tangible

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'Individuals with identical users',
        'subsections': [
            {
                'name': 'Individuals connected to SAP users for which identical SAP users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'group_by_related': {
                    paths.ConsolidatedIndividual.to_sap_user: {
                        '_fields': [
                            'name',
                        ],
                        'name__ne': None,
                    },
                },
            },
        ],
    },
    {
        'name': 'Individuals with identical users',
        'subsections': [
            {
                'name': 'Individuals connected to EBS users for which identical EBS users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'group_by_related': {
                    paths.ConsolidatedIndividual.to_ebs_user: {
                        '_fields': ['email_address', 'name'],
                        'email_address__ne': None,
                        'name__ne': None,
                    },
                },
            },
        ],
    },
    {
        'name': 'Individuals with identical EntraId users',
        'subsections': [
            {
                'name': 'Individuals connected to EntraIdAccount for which identical M365 users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'group_by_related': {
                    paths.ConsolidatedIndividual.to_entra_id_account: {
                        '_fields': ['principal_name', 'display_name', 'email_address'],
                        'principal_name__ne': None,
                        'display_name__ne': None,
                        'email_address__ne': None,
                    },
                },
            },
        ],
    },
]

MANUAL_CONSOLIDATIONS = [
    {
        'name': 'Individuals with similar users',
        'subsections': [
            {
                'name': 'Individuals connected to SAP users for which similar SAP users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'min_similar_fields': 2,
                'group_by_similar_related': {
                    paths.ConsolidatedIndividual.to_sap_user: {
                        '_fields': {
                            'email': 0.7,
                            'first_name': 0.7,
                            'last_name': 0.7,
                            'name': 0.7,
                        },
                    },
                },
            },
        ],
    },
    {
        'name': 'Individuals with similar users',
        'subsections': [
            {
                'name': 'Individuals connected to EBS users for which similar EBS users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'min_similar_fields': 2,
                'group_by_similar_related': {
                    paths.ConsolidatedIndividual.to_ebs_user: {
                        '_fields': {
                            'email_address': 0.7,
                            'name': 0.7,
                        },
                    },
                },
            },
        ],
    },
    {
        'name': 'Individuals with similar users',
        'subsections': [
            {
                'name': 'Individuals connected to EntraIdAccount for which similar M365 users exist',
                'model_class': tangible.ConsolidatedIndividual,
                'min_similar_fields': 2,
                'group_by_similar_related': {
                    paths.ConsolidatedIndividual.to_entra_id_account: {
                        '_fields': {
                            'principal_name': 0.7,
                            'display_name': 0.7,
                        },
                    },
                },
            },
        ],
    },
]
