# %%
from taskrunner.task_utils.reporting import ExcelReport, FormatName, ReportField, ReportGroup

from augmentation.reports.fmw_details import filter_view
from identification.reports.fmw_details import get_fmw_details_view

# %%
JAVA_DETAILS_HEADERS = [
    ReportField('Machine'),
    ReportField('Domain Name', required=False),
    ReportField('IP Address', required=False),
    ReportField('Machine Name'),
    ReportField('UUID', required=False),
    ReportField('Operating System'),
    ReportField('OS Bitness', comment='32-bit or 64-bit operating system.'),
    ReportField('Processor Type'),
    ReportField(
        'Number of Logical Processors',
        comment='Number of logical processors for virtual machines, and threads for physical machines. Please note that if the threads per core count is not available, hyperthreading is assumed (2 threads per core).',
    ),
    ReportField('VM Name', required=False),
    ReportField('Machine Type'),
    ReportField('Business Unit', required=False),
    ReportField('Environment Designation', required=False),
    ReportField(
        'Last Scan Date',
        required=False,
        comment='The most recent date this machine was scanned. Will take the most recent value from all sources where this data is available (FNMS, SNOW, SoftwareOne Scripts).',
    ),
    ReportField('Classification'),
    ReportGroup(
        'Licensable Product',
        ReportField('Java Profile'),
        ReportField('Product Classification'),
        ReportField('Publisher'),
        ReportField('Name'),
    ),
    ReportGroup(
        'Software Components',
        ReportField('Normalized Component'),
        ReportField('Component'),
        ReportField('Version'),
        ReportField('Edition', required=False),
        ReportField('Installation Path'),
    ),
    ReportGroup(
        'Related Application',
        ReportField('Publisher'),
        ReportField('Name'),
        ReportField('Version'),
    ),
    ReportField('Comments', required=False),
    ReportField('Internal Note', required=False),
    ReportGroup(
        'Source',
        ReportField('Evidence Type'),
        ReportField('Evidence File'),
        ReportField('Evidence Set'),
    ),
    ReportGroup(
        'Vulnerabilities',
        ReportField('Total', required=False),
        ReportField('Max V2 Base', required=False),
        ReportField('Max V2 Impact', required=False),
        ReportField('Max V2 Exploitability', required=False),
        ReportField('Mean V2 Base', required=False),
        ReportField('Mean V2 Impact', required=False),
        ReportField('Mean V2 Exploitability', required=False),
        ReportField('Max V3 Base', required=False),
    ),
]

TITLE = 'Java Configuration - Customer Name'

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_java_configuration.xlsx', 'java_configuration_report']


# %%
def generate_java_configuration_report():
    with ExcelReport('6_java_configuration.xlsx', sequential=False) as report:
        java_sheet = report.add_styled_nested_data_sheet(
            **filter_view(get_fmw_details_view(include_java_vulnerabilities=True), JAVA_DETAILS_HEADERS),
            name='Java Configuration',
        )
        java_sheet.write(1, 12, TITLE, report.get_or_create_format(FormatName.COMMENTS_TITLE))


# %%
def run(*args):
    report_data = filter_view(get_fmw_details_view(include_java_vulnerabilities=True), JAVA_DETAILS_HEADERS)
    generate_java_configuration_report()
    return {'file~6_java_configuration.xlsx': True, 'java_configuration_report': report_data}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
