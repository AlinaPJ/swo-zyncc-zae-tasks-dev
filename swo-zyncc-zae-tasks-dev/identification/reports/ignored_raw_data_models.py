# %%
import json

from zae_data_models import (
    fnms,
    generic,
    oracle_db,
    raw_data_loading_model_list,
    sccm,
    snow,
    unix,
)

from taskrunner.graphdb import IgnoredMode, db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from identification.reports import duplicate_machines
from shared import raw_paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_ignored_raw_data_models.xlsx']


# %%
# The grouping is for classes we specifically want to display fields from, so an FNMS raw data model
# may end up in 'Other' automatically if we don't expect to display any specific fields for it
IGNORED_MODELS_CATALOG = {
    'FNMS': {
        fnms.CloudServiceProvider: ['inventory_date'],
        fnms.InventoryDevice: ['status', 'last_inventory_date'],
        fnms.VirtualDevicesAndClusters: ['last_inventory_date'],
    },
    'SCCM': {
        sccm.VGsComputerSystem: ['status', 'time_stamp'],
        sccm.VRSystem: ['obsolete', 'decommissioned'],
    },
    'Snow': {
        snow.AllComputers: ['status', 'last_scanned'],
        snow.AllVirtualServers: ['status', 'last_scanned'],
        snow.ApplicationsPerComputer: ['status', 'last_scanned'],
        snow.PhysicalAndVirtualServersPerDatacenter: ['status', 'last_scanned'],
    },
    'Oracle DB': {
        oracle_db.MgmtFuStatistics: ['last_sample_date', 'last_usage_date'],
        oracle_db.DbaFeatureUsageStatistics: ['last_sample_date', 'last_usage_date'],
        oracle_db.Dual: ['sysdate'],
        generic.ProcessedMetadata: ['date'],
    },
    'CPU Queries': {
        unix.Date: ['date'],
    },
}

ignored_models = [model_class for models in IGNORED_MODELS_CATALOG.values() for model_class in models]

IGNORED_MODELS_CATALOG.update(
    {
        'Other': {model_class: [] for model_class in raw_data_loading_model_list if model_class not in ignored_models},
    },
)

path_to_evidence_files = raw_paths.RawDataModel.to_evidence_file


def get_raw_data_columns(raw_data_model, model_type):
    return ReportGroup(
        model_type,
        ReportGroup(
            raw_data_model.__class__.__name__,
            *[
                ReportField(field, value=getattr(raw_data_model, field, None))
                for field in IGNORED_MODELS_CATALOG[model_type][raw_data_model.__class__]
            ],
        ),
    )


def get_ignored_raw_data_models():
    """Gets all relevant raw data models marked as ignored, grouped by type, from the database.

    Returns:
        dict: dictionary of raw data model objects marked as ignored with the keys being the type of raw data model and
        the values being a list of the ignored raw data model objects belonging to that type.
    """
    found_models = {model_type: [] for model_type in IGNORED_MODELS_CATALOG}

    for model_type, models in IGNORED_MODELS_CATALOG.items():
        for model_class in models:
            found_models[model_type].extend(
                db.all(
                    model_class,
                    ignored_mode=IgnoredMode.ONLY_IGNORED,
                ),
            )

    return found_models


def get_ignored_raw_data_models_overview():
    lines = []

    ignored_raw_data_models = get_ignored_raw_data_models()

    for model_type, models in ignored_raw_data_models.items():
        lines.extend(
            [
                get_raw_data_columns(model, model_type),
                duplicate_machines.get_evidence_file_columns(db.get_related(model, path_to_evidence_files)),
                ReportField('JSON', value=json.dumps(dict(model.__repr_args__()))),
            ]
            for model in models
        )

    header = [
        *[
            ReportGroup(
                header,
                *[
                    ReportGroup(
                        model.__name__,
                        *[ReportField(field) for field in fields],
                    )
                    for model, fields in models.items()
                ],
            )
            for header, models in IGNORED_MODELS_CATALOG.items()
        ],
        ReportGroup(
            'Evidence Files',
            ReportField('identified_type'),
            ReportField('identified_evidence_set_type'),
            ReportField('path'),
            ReportField('name'),
        ),
        ReportField('JSON'),
    ]

    descriptions = [
        'This overview shows all raw data models marked as ignored in the database and their associated evidence files.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


def generate_ignored_raw_data_models_report():
    with ExcelReport('5_ignored_raw_data_models.xlsx') as report:
        report.add_styled_data_sheet(
            **get_ignored_raw_data_models_overview(),
            name='Ignored RDMs Overview',
        )


# %%
def run(*args):
    generate_ignored_raw_data_models_report()
    return {'file~5_ignored_raw_data_models.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
