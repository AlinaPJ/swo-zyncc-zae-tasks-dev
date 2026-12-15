# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from augmentation import utils
from identification.reports.fmw_details import get_java_profile
from inventory.products import ProductName
from shared import consolidated_paths as paths

INPUT = ['saved_augmentations']
OUTPUT = ['file~6_java_deployment_summary.xlsx', 'java_deployment_summary_report']

# Constants
RELEVANT_JAVA_PRODUCTS = {
    ProductName.JAVA_PLATFORM.value,
    ProductName.JAVA_VM.value,
    ProductName.JDK.value,
    ProductName.JRE.value,
    ProductName.JROCKIT.value,
    ProductName.JROCKIT_JDK.value,
    ProductName.JROCKIT_JRE.value,
    ProductName.JAVA_FX.value,
    ProductName.JAVA_FX_SCENE_BUILDER.value,
    ProductName.JAVA_AMC_AGENT.value,
    ProductName.JAVA_FLIGHT_RECORDER.value,
    ProductName.JAVA_MISSION_CONTROL.value,
    ProductName.JAVA_USAGE_TRACKER.value,
    ProductName.JAVA_UNLOCK_COMMERCIAL_FEATURES.value,
    ProductName.JDK_MISSION_CONTROL.value,
}

VALID_PUBLISHERS = {'oracle', 'sun', None}
COMMERCIAL_JAVA_PROFILES = {'OTN', 'Commercial Feature'}


def get_java_count_formula(classification_filter=None, commercial_filter=False):
    """Generate an Excel formula to count unique Java machines from the Java Configuration sheet.

    Args:
        classification_filter: Optional classification value to filter by (e.g., 'workstation', 'server', 'vdi')
        commercial_filter: Whether to filter for commercial Java only

    Returns:
        str: Excel formula string that counts unique machines matching the criteria
    """
    # Hardcoded column references for Java Configuration sheet
    # Machine: Column B, Classification: Column O, Product Classification: Column Q
    machine_range = "'Java Configuration'!$B$7:$B$1048576"
    classification_range = "'Java Configuration'!$P$7:$P$1048576"
    product_classification_range = "'Java Configuration'!$R$7:$R$1048576"

    # Build the filter conditions
    filter_conditions = []

    if classification_filter:
        filter_conditions.append(f'({classification_range}="{classification_filter}")')

    if commercial_filter:
        filter_conditions.append(f'({product_classification_range}="Commercial")')

    # Combine filter conditions with multiplication (AND logic)
    if filter_conditions:
        combined_filter = ' * '.join(filter_conditions)
        formula = f'=IFERROR(SUM(--(LEN(UNIQUE(FILTER({machine_range}, {combined_filter}))) > 0)), 0)'
    else:
        # No filters - count all unique machines
        formula = f'=IFERROR(SUM(--(LEN(UNIQUE({machine_range})) > 0)), 0)'

    return formula


def get_java_deployment_statistics():
    """Collect statistics on Java deployment by classification."""
    stats = {
        'server': {'java_machines': set(), 'commercial_machines': set()},
        'workstation': {'java_machines': set(), 'commercial_machines': set()},
        'vdi': {'java_machines': set(), 'commercial_machines': set()},
        'unclassified': {'java_machines': set(), 'commercial_machines': set()},
    }

    # Define relationship paths
    path_to_software_components = paths.ConsolidatedAbstractMachine.to_software_component
    path_to_software_product = paths.ConsolidatedSoftwareComponent.to_product
    path_to_fnms_application = paths.ConsolidatedSoftwareComponent.to_fnms_application

    # Iterate all machines
    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        classification = utils.machine_classifier(machine)

        software_components = db.get_related_iter(
            machine,
            path_to_software_components,
            select_related=(path_to_software_product, path_to_fnms_application),
        )

        has_java = False
        is_commercial = False

        for software_component in software_components:
            products_list = software_component._related.get(path_to_software_product, [])
            product = products_list[0] if products_list else None

            # Check if relevant Java component
            if product and product.name in RELEVANT_JAVA_PRODUCTS and software_component.publisher in VALID_PUBLISHERS:
                has_java = True

                # Check if commercial
                fnms_application_objects = software_component._related.get(path_to_fnms_application, [])
                fnms_application_object = fnms_application_objects[0] if fnms_application_objects else None

                # 1. Check Product Classification
                if (
                    fnms_application_object
                    and fnms_application_object.classification
                    and fnms_application_object.classification.lower() == 'commercial'
                ):
                    is_commercial = True
                    continue

                # 2. Check Java Profile
                classification_value = (
                    fnms_application_object.classification.lower()
                    if fnms_application_object and fnms_application_object.classification
                    else None
                )
                java_profile = get_java_profile(product, software_component, classification_value)

                if java_profile in COMMERCIAL_JAVA_PROFILES:
                    is_commercial = True

        # Update statistics
        if has_java:
            stats[classification]['java_machines'].add(machine._id)
            if is_commercial:
                stats[classification]['commercial_machines'].add(machine._id)

    return stats


def get_java_deployment_summary_view(java_config_sheet=None, java_config_column_indexes=None):
    """Generate report data.

    Args:
        java_config_sheet: Optional CustomWorksheet for Java Configuration sheet (for formulas in unified report)
        java_config_column_indexes: Optional column indexes mapping (for formulas in unified report)

    Returns:
        dict: Report data with header and lines
    """
    # Calculate static values (used when generating standalone report or as fallback)
    stats = get_java_deployment_statistics()

    header = [
        ReportField('Device Type'),
        ReportField('No. of Unique Java Devices'),
        ReportField('No. of Unique Devices with Oracle Commercial Java'),
    ]

    lines = []

    # Determine if we should use formulas or static values
    use_formulas = java_config_sheet is not None and java_config_column_indexes is not None

    # Keep track of totals for static values
    total_java = 0
    total_commercial = 0

    # Order: Workstations, Servers, VDI, Unclassified
    for classification, label in [
        ('workstation', 'Workstations'),
        ('server', 'Servers'),
        ('vdi', 'VDI'),
        ('unclassified', 'Unclassified'),
    ]:
        if use_formulas:
            # Generate formulas that reference the Java Configuration sheet
            java_count_value = get_java_count_formula(
                classification_filter=classification,
                commercial_filter=False,
            )
            commercial_count_value = get_java_count_formula(
                classification_filter=classification,
                commercial_filter=True,
            )
        else:
            # Use static values calculated from the database
            java_count_value = len(stats[classification]['java_machines'])
            commercial_count_value = len(stats[classification]['commercial_machines'])
            total_java += java_count_value
            total_commercial += commercial_count_value

        lines.append(
            [
                ReportField('Device Type', value=label),
                ReportField('No. of Unique Java Devices', value=java_count_value),
                ReportField('No. of Unique Devices with Oracle Commercial Java', value=commercial_count_value),
            ],
        )

    # Add Total row
    if use_formulas:
        # Total row uses SUM of the rows above
        total_java_formula = '=SUM($C$6:$C$9)'
        total_commercial_formula = '=SUM($D$6:$D$9)'
        lines.append(
            [
                ReportField('Device Type', value='Total'),
                ReportField('No. of Unique Java Devices', value=total_java_formula),
                ReportField('No. of Unique Devices with Oracle Commercial Java', value=total_commercial_formula),
            ],
        )
    else:
        # Use calculated static totals
        lines.append(
            [
                ReportField('Device Type', value='Total'),
                ReportField('No. of Unique Java Devices', value=total_java),
                ReportField('No. of Unique Devices with Oracle Commercial Java', value=total_commercial),
            ],
        )

    return {'data': lines, 'header': header}


def generate_java_deployment_summary_report():
    """Generate the Excel report."""
    with ExcelReport('6_java_deployment_summary.xlsx') as report:
        report.add_styled_data_sheet(
            **get_java_deployment_summary_view(),
            name='Java Deployment Summary',
        )


def run(*args):
    """Task entry point."""
    report_data = get_java_deployment_summary_view()
    generate_java_deployment_summary_report()
    return {
        'file~6_java_deployment_summary.xlsx': True,
        'java_deployment_summary_report': report_data,
    }


if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
