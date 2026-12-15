# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from inventory.utils import get_machine_name_field
from licensing.metrics import LICENSABLE_UNIT_TYPES
from shared import consolidated_paths as paths
from shared.report_formulas import Formula

# %%
INPUT = ['consumptions']
OUTPUT = ['file~7_licensable_units_overview.xlsx']


# %%
def get_licensable_units_overview():
    path_to_licensable_units = paths.ConsolidatedAbstractMachine.to_licensable_unit
    path_to_metric_calculation_message = paths.LicensableUnit.to_metric_calculation_message
    all_machines = db.filter_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[path_to_licensable_units],
    )

    lines = []
    for machine in all_machines:
        for licensable_unit in machine._related[path_to_licensable_units]:
            lu_messages = db.get_related(licensable_unit, path_to_metric_calculation_message)

            lines.append(
                [
                    ReportField('Machine Name', machine, get_machine_name_field(machine)),
                    ReportField('Domain', machine, 'domain_name'),
                    ReportField(
                        'Warnings/Errors',
                        value='; '.join(sorted({lu_message.message for lu_message in lu_messages})),
                    ),
                    ReportGroup(
                        'Licensable Units',
                        *[
                            ReportField(metric.full_name, licensable_unit, metric.name)
                            for metric in LICENSABLE_UNIT_TYPES
                            if getattr(licensable_unit, metric.name, None)
                        ],
                    ),
                ],
            )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('Warnings/Errors', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Licensable Units',
            *[ReportField(metric.full_name, formula=Formula.COUNT) for metric in LICENSABLE_UNIT_TYPES],
        ),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def generate_report():
    with ExcelReport('7_licensable_units_overview.xlsx') as report:
        report.add_styled_data_sheet(
            **get_licensable_units_overview(),
            name='Licenseable Units',
        )


# %%
def run(*args):
    generate_report()
    return {'file~7_licensable_units_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
