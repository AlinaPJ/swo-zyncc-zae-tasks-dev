# %%
import operator

from datetime import date
from itertools import groupby

import regex as re

from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from shared import consolidated_paths as paths

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_database_instance_distribution.xlsx', 'instance_distribution_report']

# %%
path_to_db_instances = paths.ConsolidatedSoftwareComponent.to_db_instance

DATABASE_EDITION_MAPPING = {
    'enterprise': 'DB_EE',
    'standard': 'DB_SE',
    'standard 1': 'DB_SE1',
    'standard 2': 'DB_SE2',
    'personal': 'DB_PE',
    'express': 'DB_XE',
}


# %%
def get_standard_oracle_database_version_sheet():
    standard_oracle_database_versions = [
        ('8', date(2003, 12, 31), date(2006, 12, 31), 'Indefinite'),
        ('8i (8.1.x)', date(2004, 12, 31), date(2006, 12, 31), 'Indefinite'),
        ('9i (9.0.x)', date(2004, 6, 30), 'Not Available', 'Indefinite'),
        ('9i R2 (9.2.x)', date(2007, 7, 31), date(2010, 7, 31), 'Indefinite'),
        ('10g (10.1.x)', date(2009, 1, 31), date(2012, 1, 31), 'Indefinite'),
        ('10g R2 (10.2.x)', date(2010, 7, 31), date(2013, 7, 31), 'Indefinite'),
        ('11g R1 (11.1.x)', date(2012, 8, 31), date(2015, 8, 31), 'Indefinite'),
        ('11g R2 (11.2.x)', date(2015, 1, 31), date(2020, 12, 31), 'Indefinite'),
        ('12c R1 (12.1.x)', date(2018, 7, 31), date(2021, 7, 31), 'Indefinite'),
        ('12c R2 (12.2.x)', date(2020, 11, 30), date(2025, 3, 31), 'Indefinite'),
        ('18c', date(2021, 6, 30), date(2024, 6, 30), 'Indefinite'),
        ('19c', date(2024, 4, 30), date(2027, 4, 30), 'Indefinite'),
        ('21c', date(2023, 4, 30), 'Not Available', 'Indefinite'),
        ('23c', 'TBD', 'TBD', 'Indefinite'),
    ]

    column_names = [
        'Oracle Database Version',
        'Premier Support End Date',
        'Extended Support End Date',
        'Sustaining Support End Date',
    ]

    headers = [
        ReportField('Oracle Database Version'),
        ReportField(
            'Premier Support End Date',
            comment='Full support including regular updates, fixes, security patches, and new features.',
        ),
        ReportField(
            'Extended Support End Date',
            comment='Additional support available for a fee, including critical security updates and fixes, but with no new features.',
        ),
        ReportField(
            'Sustaining Support End Date',
            comment='Ongoing support without new fixes, security patches, or updates, primarily providing access to existing documentation and self-help resources.',
        ),
    ]

    data = [
        [ReportField(name, value=value) for name, value in zip(column_names, row, strict=True)]
        for row in standard_oracle_database_versions
    ]
    return {'data': data, 'header': headers}


# %%
def sort_component_by_version(component):
    if not component.version:
        integer_version_parts = (0,)
    else:
        integer_version_parts = tuple(
            int(version_part) for version_part in re.split(r'[^\d]+', component.version) if version_part
        )
    return integer_version_parts, component.version or '', component.edition or ''


# %%
def get_database_software_components():
    """Get the software components for oracle databases."""
    return db.filter(
        model_class=infrastructure.ConsolidatedSoftwareComponent,
        select_related=[path_to_db_instances],
        publisher='oracle',
        type=SoftwareComponentType.DATABASE,
    )


# %%
def get_total_instance_count_per_version(software_components):
    lines = []
    sorted_components = sorted(
        software_components,
        key=sort_component_by_version,
    )
    version_grouped_software_components = groupby(sorted_components, key=operator.attrgetter('version'))
    for version, group in version_grouped_software_components:
        version_components = list(group)
        version_instance_count = 0
        grouped_by_edition = groupby(version_components, key=operator.attrgetter('edition'))
        edition_instance_count = {edition_name: None for edition_name in DATABASE_EDITION_MAPPING.values()}
        for edition, edition_group in grouped_by_edition:
            edition_instances = [component._related[path_to_db_instances] for component in edition_group]
            edition_instance_count.update({DATABASE_EDITION_MAPPING.get(edition, 'Other'): len(edition_instances)})

        # Total Instance Count
        for component in version_components:
            db_instances = component._related[path_to_db_instances]
            version_instance_count += len(db_instances)

        lines.append(
            {
                'data': [
                    ReportField('Versions', value=version or 'Unknown'),
                    ReportField('Total Instance Count', value=version_instance_count),
                    *[
                        ReportField(header=edition, value=edition_instance_count.get(edition))
                        for edition in DATABASE_EDITION_MAPPING.values()
                    ],
                ],
            },
        )
    return lines


# %%
def get_database_instance_distribution():
    software_components = get_database_software_components()
    data = get_total_instance_count_per_version(software_components)

    header = [
        ReportField('Versions'),
        ReportField('Total Instance Count'),
        *[ReportField(header=edition, auto_hide=True) for edition in DATABASE_EDITION_MAPPING.values()],
    ]

    return {'header': header, 'data': data}


# %%
def generate_doughnut_chart(report, sheet_name='Database Instance Distribution'):
    worksheet = report._workbook.get_worksheet_by_name(sheet_name)
    doughnut_chart = report._workbook.add_chart({'type': 'doughnut'})

    # Set the chart's domain and range, scale factor based on data length:
    first_row = 6 - 1
    last_row = worksheet.dim_rowmax - 1
    last_col = worksheet.dim_colmax
    scale_factor = max(1, last_row / 10)

    doughnut_chart.add_series(
        {
            'name': sheet_name,
            'categories': [sheet_name, first_row, 1, last_row, 1],
            'values': [sheet_name, first_row, 2, last_row, 2],
        },
    )
    doughnut_chart.set_title({'name': 'Database Instance Distribution by Version'})
    doughnut_chart.set_size({'x_scale': scale_factor, 'y_scale': scale_factor})
    worksheet.insert_chart(first_row, last_col + 1, doughnut_chart)


# %%
def generate_database_instance_distribution_report():
    with ExcelReport('6_database_instance_distribution.xlsx', use_cell_variants=False) as report:
        instance_distribution_report = get_database_instance_distribution()
        report.add_styled_nested_data_sheet(
            **instance_distribution_report,
            name='Database Instance Distribution',
        )
        report.add_styled_data_sheet(
            **get_standard_oracle_database_version_sheet(),
            name='Support for DB Versions',
        )
        generate_doughnut_chart(report)

    return instance_distribution_report


# %%
def run(*args):
    instance_distribution_report = generate_database_instance_distribution_report()
    return {
        'file~6_database_instance_distribution.xlsx': True,
        'instance_distribution_report': instance_distribution_report,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
