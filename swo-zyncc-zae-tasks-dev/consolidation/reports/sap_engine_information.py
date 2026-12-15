# %%
from enum import Enum

from zae_data_models import infrastructure

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from shared import consolidated_paths as paths
from transformations.lookup_tables.sap.engines import SAP_ENGINES
from transformations.utils import IGNORED

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~4_sap_engine_information.xlsx']

# %%
path_to_usages = paths.ConsolidatedSapEngine.to_usages
path_to_instance = paths.ConsolidatedSapUsage.to_instance
path_to_system = paths.ConsolidatedSapInstance.to_system


# %%
class SapReportFields(Enum):
    APPLICATION = 'Software Solutions / Packages'
    COMPONENT = 'Component'
    CONSOLIDATED_MEASUREMENT_RESULTS = 'Consolidated Measurement Results'
    DEFINITION_OF_OBJECTS = 'Definition of Objects'
    DESCRIPTION_OF_METRIC = 'Description of Metric'
    END_DATE = 'End Date'
    ENGINE_ID = 'Engine ID'
    ID = 'ID'
    INSTANCE_ID = 'Client ID'
    MEASUREMENT_COUNT = 'Measurement Count'
    MEAS_ID = 'Meas ID'
    NAME_OF_METRIC = 'Name of Metric'
    OTHER_INFORMATION = 'Other Information'
    OTHER_LICENSING_INFORMATION = 'Other Licensing Information'
    PRODUCT_DESCRIPTION = 'Product Description'
    RELEVANT = 'Relevant Y/N'
    SAP_NOTES = 'SAP Notes'
    SHORT_DEFINITION = 'Short Definition'
    START_DATE = 'Start Date'
    SYSTEM_ID = 'System ID'
    THRESHOLD = 'Threshold Value'

    def header(self):
        return ReportField(self.value)

    def cell(self, val):
        return ReportField(self.value, value=val, required=False)


# %%
def get_all_lut_sap_engines_information():
    """Function that generates the report headers and lines for all SAP Engine LUT entries."""
    header = [
        SapReportFields.ENGINE_ID.header(),
        SapReportFields.NAME_OF_METRIC.header(),
        SapReportFields.APPLICATION.header(),
        SapReportFields.DESCRIPTION_OF_METRIC.header(),
        SapReportFields.PRODUCT_DESCRIPTION.header(),
        SapReportFields.RELEVANT.header(),
        SapReportFields.THRESHOLD.header(),
        SapReportFields.SAP_NOTES.header(),
        SapReportFields.COMPONENT.header(),
        SapReportFields.OTHER_LICENSING_INFORMATION.header(),
        SapReportFields.OTHER_INFORMATION.header(),
    ]

    lines = []
    for engine_lookup_key, engine_lookup_value in SAP_ENGINES.items():
        if engine_lookup_value == IGNORED:
            continue

        lines.append(
            [
                SapReportFields.ENGINE_ID.cell(engine_lookup_key),
                SapReportFields.NAME_OF_METRIC.cell(engine_lookup_value.get('metric', None)),
                SapReportFields.APPLICATION.cell(engine_lookup_value.get('product_name', None)),
                SapReportFields.DESCRIPTION_OF_METRIC.cell(
                    engine_lookup_value.get('metric_count_information', None),
                ),
                SapReportFields.PRODUCT_DESCRIPTION.cell(
                    engine_lookup_value.get('product_description', None),
                ),
                SapReportFields.RELEVANT.cell(engine_lookup_value.get('relevant', None)),
                SapReportFields.THRESHOLD.cell(engine_lookup_value.get('metric_count', None)),
                SapReportFields.SAP_NOTES.cell(
                    engine_lookup_value.get('recommended_sap_notes', None),
                ),
                SapReportFields.COMPONENT.cell(engine_lookup_value.get('component', None)),
                SapReportFields.OTHER_LICENSING_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_licensing_information", "")}',
                ),
                SapReportFields.OTHER_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_information", "")}',
                ),
            ],
        )

    return {'data': lines, 'header': header}


# %%
def get_sap_engine_information():
    # Instances
    lines = []
    for engine in db.all_iter(infrastructure.ConsolidatedSapEngine, select_related=[path_to_usages]):
        engine_lookup_value = SAP_ENGINES.get(engine.unit, None)

        if engine_lookup_value:
            engine_line = [
                SapReportFields.APPLICATION.cell(engine_lookup_value.get('product_name')),
                SapReportFields.NAME_OF_METRIC.cell(engine_lookup_value.get('metric')),
                SapReportFields.DESCRIPTION_OF_METRIC.cell(
                    engine_lookup_value.get('metric_count_information'),
                ),
                SapReportFields.PRODUCT_DESCRIPTION.cell(
                    engine_lookup_value.get('product_description', None),
                ),
                SapReportFields.RELEVANT.cell(engine_lookup_value.get('relevant')),
                SapReportFields.THRESHOLD.cell(engine_lookup_value.get('metric_count')),
                SapReportFields.SAP_NOTES.cell(engine_lookup_value.get('recommended_sap_notes')),
                SapReportFields.COMPONENT.cell(engine_lookup_value.get('component')),
                SapReportFields.OTHER_LICENSING_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_licensing_information", "")}',
                ),
                SapReportFields.OTHER_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_information", "")}',
                ),
            ]
        else:
            engine_line = []

        period_start_dates = set()
        period_end_dates = set()
        instance_names = set()
        system_names = set()
        system_lines = []

        usages = engine._related[path_to_usages]
        for usage in usages:
            if usage.period_start_date:
                period_start_dates.add(usage.period_start_date)

            if usage.period_end_date:
                period_end_dates.add(usage.period_end_date)

            try:
                instance = db.get_one_related(usage, path_to_instance)
                try:
                    system = db.get_one_related(instance, path_to_system)
                except ObjectDoesNotExist:
                    system = None
                else:
                    system_names.add(getattr(system, 'id', None))
                    system_lines.append(
                        [
                            SapReportFields.MEASUREMENT_COUNT.cell(getattr(usage, 'counter', None)),
                            SapReportFields.SYSTEM_ID.cell(getattr(system, 'id', None)),
                            SapReportFields.INSTANCE_ID.cell(getattr(instance, 'name', None)),
                        ],
                    )
            except ObjectDoesNotExist:
                instance = None
            else:
                instance_names.add(getattr(instance, 'name', None))

        lines.extend(
            [
                SapReportFields.ID.cell(engine.unit.zfill(4) if getattr(engine, 'unit', None) else None),
                SapReportFields.MEAS_ID.cell(
                    engine.stat_system_generic_id.zfill(4) if getattr(engine, 'stat_system_generic_id', None) else None,
                ),
                SapReportFields.START_DATE.cell(min(period_start_dates, default=None)),
                SapReportFields.END_DATE.cell(max(period_end_dates, default=None)),
                *system_line,
                *engine_line,
            ]
            for system_line in system_lines
        )

    header = [
        SapReportFields.SYSTEM_ID.header(),
        SapReportFields.INSTANCE_ID.header(),
        SapReportFields.ID.header(),
        SapReportFields.APPLICATION.header(),
        SapReportFields.MEAS_ID.header(),
        SapReportFields.NAME_OF_METRIC.header(),
        SapReportFields.DESCRIPTION_OF_METRIC.header(),
        SapReportFields.PRODUCT_DESCRIPTION.header(),
        SapReportFields.MEASUREMENT_COUNT.header(),
        SapReportFields.START_DATE.header(),
        SapReportFields.END_DATE.header(),
        SapReportFields.RELEVANT.header(),
        SapReportFields.THRESHOLD.header(),
        SapReportFields.SAP_NOTES.header(),
        SapReportFields.COMPONENT.header(),
        SapReportFields.SHORT_DEFINITION.header(),
        SapReportFields.DEFINITION_OF_OBJECTS.header(),
        SapReportFields.OTHER_LICENSING_INFORMATION.header(),
        SapReportFields.OTHER_INFORMATION.header(),
    ]

    column_groups = [
        [('Short Definition',), ('Definition of Objects',)],
    ]

    return {'data': lines, 'header': header, 'column_groups': column_groups}


# %%
def get_sap_engine_aggregation_information():
    # Engines
    lines = []
    for engine in db.all_iter(infrastructure.ConsolidatedSapEngine, select_related=[path_to_usages]):
        engine_lookup_value = SAP_ENGINES.get(engine.unit, None)
        if engine_lookup_value:
            engine_line = [
                SapReportFields.APPLICATION.cell(engine_lookup_value.get('product_name')),
                SapReportFields.NAME_OF_METRIC.cell(engine_lookup_value.get('metric')),
                SapReportFields.DESCRIPTION_OF_METRIC.cell(
                    engine_lookup_value.get('metric_count_information'),
                ),
                SapReportFields.PRODUCT_DESCRIPTION.cell(
                    engine_lookup_value.get('product_description', None),
                ),
                SapReportFields.RELEVANT.cell(engine_lookup_value.get('relevant')),
                SapReportFields.THRESHOLD.cell(engine_lookup_value.get('metric_count')),
                SapReportFields.SAP_NOTES.cell(engine_lookup_value.get('recommended_sap_notes')),
                SapReportFields.COMPONENT.cell(engine_lookup_value.get('component')),
                SapReportFields.OTHER_LICENSING_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_licensing_information", "")}',
                ),
                SapReportFields.OTHER_INFORMATION.cell(
                    f'{engine_lookup_value.get("other_information", "")}',
                ),
            ]
        else:
            engine_line = []

        usage_counters = []
        period_start_dates = set()
        period_end_dates = set()
        instance_names = set()
        system_names = set()

        usages = engine._related[path_to_usages]
        for usage in usages:
            if usage.period_start_date:
                period_start_dates.add(usage.period_start_date)

            if usage.period_end_date:
                period_end_dates.add(usage.period_end_date)

            try:
                instance = db.get_one_related(usage, path_to_instance)
                try:
                    system = db.get_one_related(instance, path_to_system)
                    if system.role == 'prd':
                        if usage.counter:
                            usage_counters.append(usage.counter)
                        else:
                            usage_counters.append(0)
                except ObjectDoesNotExist:
                    system = None
                else:
                    system_names.add(getattr(system, 'id', None))

            except ObjectDoesNotExist:
                instance = None
            else:
                instance_names.add(getattr(instance, 'name', None))

        lines.append(
            [
                SapReportFields.ID.cell(engine.unit.zfill(4) if getattr(engine, 'unit', None) else None),
                SapReportFields.MEAS_ID.cell(
                    engine.stat_system_generic_id.zfill(4) if getattr(engine, 'stat_system_generic_id', None) else None,
                ),
                SapReportFields.START_DATE.cell(min(period_start_dates, default=None)),
                SapReportFields.END_DATE.cell(max(period_end_dates, default=None)),
                SapReportFields.CONSOLIDATED_MEASUREMENT_RESULTS.cell(sum(usage_counters)),
                SapReportFields.SYSTEM_ID.cell(', '.join(list(system_names))),
                SapReportFields.INSTANCE_ID.cell(', '.join(list(instance_names))),
                *engine_line,
            ],
        )

    header = [
        SapReportFields.SYSTEM_ID.header(),
        SapReportFields.INSTANCE_ID.header(),
        SapReportFields.ID.header(),
        SapReportFields.APPLICATION.header(),
        SapReportFields.MEAS_ID.header(),
        SapReportFields.NAME_OF_METRIC.header(),
        SapReportFields.DESCRIPTION_OF_METRIC.header(),
        SapReportFields.PRODUCT_DESCRIPTION.header(),
        SapReportFields.START_DATE.header(),
        SapReportFields.END_DATE.header(),
        SapReportFields.RELEVANT.header(),
        SapReportFields.THRESHOLD.header(),
        SapReportFields.CONSOLIDATED_MEASUREMENT_RESULTS.header(),
        SapReportFields.SAP_NOTES.header(),
        SapReportFields.COMPONENT.header(),
        SapReportFields.SHORT_DEFINITION.header(),
        SapReportFields.DEFINITION_OF_OBJECTS.header(),
        SapReportFields.OTHER_LICENSING_INFORMATION.header(),
        SapReportFields.OTHER_INFORMATION.header(),
    ]

    column_groups = [
        [('Short Definition',), ('Definition of Objects',)],
    ]

    return {'data': lines, 'header': header, 'column_groups': column_groups}


# %%
def generate_sap_licensing_report():
    with ExcelReport('4_sap_engine_information.xlsx') as report:
        report.add_cover_sheet(show_index=True)
        report.add_styled_data_sheet(
            **get_sap_engine_information(),
            name='Application Usage Count',
            column_limit=75,
            show_branding=False,
            index_description='Report on SAP engine information.',
            row_height_20=True,
        )
        report.add_styled_data_sheet(
            **get_sap_engine_aggregation_information(),
            name='Sum Application Usage',
            column_limit=75,
            show_branding=False,
            index_description='Report on SAP engine aggregation information.',
            row_height_20=True,
        )
        report.add_styled_data_sheet(
            **get_all_lut_sap_engines_information(),
            name='Engines overview',
            show_branding=False,
            index_description='Overview of all SAP engines.',
            row_height_20=True,
        )


# %%
def run(*args):
    generate_sap_licensing_report()
    return {'file~4_sap_engine_information.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
