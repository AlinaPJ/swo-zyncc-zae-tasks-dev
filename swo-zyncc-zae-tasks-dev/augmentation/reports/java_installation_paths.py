# %%
from zae_data_models import fnms, generic, sccm, snow, softwareone_script

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from shared import consolidated_paths as paths
from transformations.sccm.transformers import related_machine_name

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_java_installation_paths.xlsx', 'java_installation_paths_report']

# Filter configuration
JAVA_PATH_INCLUDE_FILTERS = [
    'java',
    'jdk',
    'jre',
    'sdk',
    'jmc',
    'missioncontrol',
    'j2re',
    'j2sdk',
]

JAVA_FILENAME_EXCLUDE_FILTERS = [
    # Add file names to exclude as needed
]


# %%
def path_matches_include_filter(path):
    """Check if path contains any of the include filter strings (case-insensitive)."""
    if not path:
        return False
    path_lower = path.lower()
    return any(filter_string in path_lower for filter_string in JAVA_PATH_INCLUDE_FILTERS)


def filename_matches_exclude_filter(filename):
    """Check if filename matches any exclude filter (case-insensitive)."""
    if not filename or not JAVA_FILENAME_EXCLUDE_FILTERS:
        return False
    filename_lower = filename.lower()
    return any(exclude_filter.lower() == filename_lower for exclude_filter in JAVA_FILENAME_EXCLUDE_FILTERS)


# %%
def get_evidence_file_name(raw_data_model):
    """Get the evidence file name for a raw data model."""
    try:
        path_to_evidence_file = paths.RawDataRecord.to_evidence_files
        evidence_file = db.get_one_related(raw_data_model, path_to_evidence_file)
    except ObjectDoesNotExist:
        return None
    else:
        return evidence_file.name


def get_machine_name_from_sccm(software_file):
    """Get machine name from SCCM VGsSoftwareFile using resource_id lookup."""
    machine_name_result = related_machine_name(software_file.resource_id, software_file)
    return machine_name_result.get('name', '').lower() if machine_name_result else None


def get_machine_name_from_evidence_properties(evidence_property):
    """Get machine name from FNMS EvidenceProperties via JoinedWith relation to InventoryDevice."""
    try:
        path_to_inventory_device = paths.FnmsEvidenceProperties.to_inventory_device
        inventory_device = db.get_one_related(evidence_property, path_to_inventory_device)
        return inventory_device.inventory_device_name.lower() if inventory_device.inventory_device_name else None
    except ObjectDoesNotExist:
        return None


def get_machine_name_from_raw_software_component(software_component):
    """Get machine name from Generic RawSoftwareComponent via relation to RawAbstractMachine."""
    try:
        path_to_machine = paths.RawSoftwareComponent.to_raw_abstract_machine
        machine = db.get_one_related(software_component, path_to_machine)
        return machine.name.lower() if machine.name else None
    except ObjectDoesNotExist:
        return None


# %%
def get_java_installation_paths_view():
    """Generate data for Java Installation Paths report."""
    lines = []

    # Process SoftwareOne Scripts
    for java_installation in db.all_iter(softwareone_script.JavaInstallations):
        path = java_installation.java_installation_path
        if not path:
            continue
        machine_name = java_installation.machine_name.lower() if java_installation.machine_name else None
        evidence_file_name = get_evidence_file_name(java_installation)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=None, required=False),
                ReportField('File Description', value=None, required=False),
                ReportField('File Version', value=getattr(java_installation, 'version', None), required=False),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process SNOW FilesPerComputer
    for file_per_computer in db.all_iter(snow.FilesPerComputer):
        # Skip summary rows (e.g., "total: 21726")
        if file_per_computer.computer_name and file_per_computer.computer_name.lower().startswith('total:'):
            continue

        path = file_per_computer.file_path
        if not path:
            continue
        machine_name = file_per_computer.computer_name.lower() if file_per_computer.computer_name else None
        evidence_file_name = get_evidence_file_name(file_per_computer)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=None, required=False),
                ReportField('File Description', value=file_per_computer.file_description, required=False),
                ReportField(
                    'File Version',
                    value=file_per_computer.version or file_per_computer.product_version,
                    required=False,
                ),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process SNOW AllJavaInstallations
    for java_installation in db.all_iter(snow.AllJavaInstallations):
        # Skip summary rows if any (similar to FilesPerComputer)
        if java_installation.computer_name and java_installation.computer_name.lower().startswith('total:'):
            continue

        path = java_installation.home_path
        if not path:
            continue
        machine_name = java_installation.computer_name.lower() if java_installation.computer_name else None
        evidence_file_name = get_evidence_file_name(java_installation)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=None, required=False),
                ReportField('File Description', value=None, required=False),
                ReportField(
                    'File Version',
                    value=java_installation.full_version or java_installation.version,
                    required=False,
                ),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process FNMS OracleJavaWorksheet
    for java_worksheet in db.all_iter(fnms.OracleJavaWorksheet):
        path = java_worksheet.installation_path
        if not path:
            continue
        # Use virtual_machine_name if available, otherwise use physical_machine_name
        raw_machine_name = java_worksheet.virtual_machine_name or java_worksheet.physical_machine_name
        machine_name = raw_machine_name.lower() if raw_machine_name else None
        evidence_file_name = get_evidence_file_name(java_worksheet)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=None, required=False),
                ReportField('File Description', value=None, required=False),
                ReportField('File Version', value=java_worksheet.version, required=False),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process FNMS EvidenceProperties (Application Transparency)
    for evidence_property in db.all_iter(fnms.EvidenceProperties):
        path = evidence_property.installation_path
        if not path:
            continue
        file_name = evidence_property.file_name
        machine_name = get_machine_name_from_evidence_properties(evidence_property)
        evidence_file_name = get_evidence_file_name(evidence_property)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=file_name, required=False),
                ReportField('File Description', value=evidence_property.description, required=False),
                ReportField('File Version', value=evidence_property.version, required=False),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process SCCM VGsSoftwareFile
    for software_file in db.all_iter(sccm.VGsSoftwareFile):
        path = software_file.file_path
        if not path or not path_matches_include_filter(path):
            continue

        file_name = software_file.file_name
        if filename_matches_exclude_filter(file_name):
            continue

        machine_name = get_machine_name_from_sccm(software_file)
        evidence_file_name = get_evidence_file_name(software_file)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=software_file.resource_id, required=False),
                ReportField('File Name', value=file_name, required=False),
                ReportField('File Description', value=software_file.file_description, required=False),
                ReportField('File Version', value=software_file.file_version, required=False),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Process Generic RawSoftwareComponent
    for software_component in db.all_iter(generic.RawSoftwareComponent):
        path = software_component.path
        if not path:
            continue
        file_name = software_component.name
        machine_name = get_machine_name_from_raw_software_component(software_component)
        evidence_file_name = get_evidence_file_name(software_component)

        lines.append(
            [
                ReportField('Machine Name', value=machine_name, required=False),
                ReportField('ResourceID', value=None, required=False),
                ReportField('File Name', value=file_name, required=False),
                ReportField('File Description', value=None, required=False),
                ReportField('File Version', value=software_component.version_info, required=False),
                ReportField('File Path', value=path, required=False),
                ReportField('Source File', value=evidence_file_name, required=False),
            ],
        )

    # Sort by Machine Name, File Path, Source File
    lines.sort(
        key=lambda row: (
            row[0].value or '',  # Machine Name
            row[5].value or '',  # File Path
            row[6].value or '',  # Source File
        ),
    )

    header = [
        ReportField('Machine Name', comment='Name of the machine where Java component was found.'),
        ReportField('ResourceID', comment='Unique ID from Microsoft SCCM. Blank for non-SCCM sources.', auto_hide=True),
        ReportField(
            'File Name',
            comment='Name of the Java executable or binary as provided by the data source. Blank if not explicitly available in raw data.',
            auto_hide=True,
        ),
        ReportField(
            'File Description',
            comment='Description of the executable or binary from the raw data source. Available from SCCM, SNOW, and FNMS Application Transparency.',
            auto_hide=True,
        ),
        ReportField(
            'File Version',
            comment='Version of the Java component from raw data with no transformations applied.',
            auto_hide=True,
        ),
        ReportField(
            'File Path',
            comment='Installation path of Java executables or binaries from various data sources. This is the primary field and is always populated.',
        ),
        ReportField(
            'Source File',
            comment='Source file where the installation path was collected (e.g., "10 - Files per computer.csv").',
        ),
    ]

    return {'data': lines, 'header': header}


# %%
def generate_java_installation_paths_report():
    """Generate the Java Installation Paths Excel report."""
    descriptions = [
        'The below table provides an overview of the potential installation paths for the different Java software components (Oracle Java, OpenJDK alternatives, etc.) found to be deployed, and it has been created for the following purposes:',
        '1. Software Inventory: It helps identify where the Java component is installed across various systems and to understand which applications rely on Java.',
        '2. Migration Considerations: If you want to explore OpenJDK and other alternatives, you can use this report to locate existing installations to prepare for your migration efforts.',
        '',
        'Please note that the completeness and accuracy of the information as included in this overview is dependent on the full details being supplied by you during this engagement. For more information regarding each column, please check the notes of each column header.',
    ]

    with ExcelReport('6_java_installation_paths.xlsx') as report:
        java_paths_report = get_java_installation_paths_view()
        report.add_styled_data_sheet(
            **java_paths_report,
            name='Java Installation Paths',
            descriptions=descriptions,
        )
    # Add descriptions to the returned data structure for unified report
    java_paths_report['descriptions'] = descriptions
    return java_paths_report


# %%
def run(*args):
    report_data = generate_java_installation_paths_report()
    return {'file~6_java_installation_paths.xlsx': True, 'java_installation_paths_report': report_data}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
