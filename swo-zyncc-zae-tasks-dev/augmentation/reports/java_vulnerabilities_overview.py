# %%

from collections import defaultdict

from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from augmentation import utils
from identification.reports.fmw_details import (
    get_java_profile,
    get_java_vulnerabilities,
)
from inventory.products import ProductName
from shared import consolidated_paths as paths

# %%
INPUT = ['saved_augmentations']
OUTPUT = [
    'file~6_java_vulnerabilities_overview.xlsx',
    'java_vulnerability_ws_vdi_report',
    'java_vulnerability_server_report',
]

# %%
# Constants - Product names to include in the report
JAVA_PRODUCT_NAMES = {
    ProductName.JAVA_PLATFORM.value,
    ProductName.JDK.value,
    ProductName.JRE.value,
    ProductName.JROCKIT.value,
    ProductName.JROCKIT_JDK.value,
    ProductName.JROCKIT_JRE.value,
    ProductName.JAVA_VM.value,
    ProductName.JAVA_FX.value,
    ProductName.JAVA_FX_SCENE_BUILDER.value,
}


# %%
def get_java_vulnerability_metrics(product):
    """Get vulnerability metrics for a Java product.

    Wraps get_java_vulnerabilities from fmw_details and converts to dict format.

    Args:
        product: SoftwareProduct instance

    Returns:
        Dictionary with vulnerability metrics (total, max/mean scores, etc.)
    """
    # Get vulnerabilities using fmw_details function
    # Returns a list with a ReportGroup containing ReportFields
    vuln_report_groups = get_java_vulnerabilities(product)

    # Initialize default metrics
    metrics = {
        'total': 0,
        'max_v2_base': None,
        'max_v2_impact': None,
        'max_v2_exploitability': None,
        'mean_v2_base': None,
        'mean_v2_impact': None,
        'mean_v2_exploitability': None,
        'max_v3_base': None,
    }

    # Extract values from ReportGroup if it exists
    if vuln_report_groups:
        report_group = vuln_report_groups[0]
        # ReportGroup contains ReportField objects
        for field in report_group.fields:
            field_name = field.header.lower().replace(' ', '_')
            metrics[field_name] = field.value

    return metrics


# %%
def determine_commercial_freeware(classification, java_profile):
    """Determine if a Java component is Commercial or Freeware.

    Args:
        classification: Product classification from fnms.Application (lowercase)
        java_profile: Java profile string from get_java_profile()

    Returns:
        'Commercial', 'Freeware', or None
    """
    if classification == 'commercial' or java_profile in ('OTN', 'Commercial Feature'):
        return 'Commercial'
    elif classification == 'freeware' or java_profile in ('BCLA', 'NFTC'):
        return 'Freeware'
    else:
        return None


# %%
def collect_java_components_by_classification(classifications):
    """Collect Java components grouped by (publisher, product.name, version) for specified classifications.

    Args:
        classifications: List of classification strings (e.g., ['workstation', 'vdi'])

    Returns:
        List of dicts with component information and counts
    """
    # Setup paths for relationships
    path_to_machine = paths.ConsolidatedSoftwareComponent.to_abstract_machine

    path_to_software_product = paths.ConsolidatedSoftwareComponent.to_product

    path_to_fnms_application = paths.ConsolidatedSoftwareComponent.to_fnms_application

    # Aggregation dictionary
    aggregation = defaultdict(
        lambda: {
            'product': None,
            'software_component': None,
            'count': 0,
            'commercial_freeware': None,
        },
    )

    # Query all software components with related machines and products
    software_components = db.filter(
        model_class=infrastructure.ConsolidatedSoftwareComponent,
        select_related=[path_to_machine, path_to_software_product, path_to_fnms_application],
    )

    for software_component in software_components:
        # Get related machine
        machines = software_component._related.get(path_to_machine, [])
        if not machines:
            continue

        machine = machines[0]

        # Get machine classification
        machine_classification = utils.machine_classifier(machine)

        # Skip if not in target classifications
        if machine_classification not in classifications:
            continue

        # Get product from relationship
        products_list = software_component._related.get(path_to_software_product, [])

        if not products_list:
            continue

        product = products_list[0]

        # Skip if not a Java product
        if product.name not in JAVA_PRODUCT_NAMES:
            continue

        # Get classification from fnms.Application if exists
        classification = None
        fnms_applications = software_component._related.get(path_to_fnms_application, [])
        if fnms_applications:
            fnms_app = fnms_applications[0]
            if hasattr(fnms_app, 'classification') and fnms_app.classification:
                classification = fnms_app.classification.lower()

        # Calculate java_profile using software_component attributes
        java_profile = get_java_profile(product, software_component, classification)

        # Calculate commercial_freeware
        commercial_freeware = determine_commercial_freeware(classification, java_profile)

        # Create key - use software_component attributes for grouping
        # Display publisher from software_component (can be None)
        # Use software_component.name for component name and software_component.version
        key = (software_component.publisher, software_component.name, software_component.version)

        # Initialize if not exists
        if aggregation[key]['product'] is None:
            aggregation[key]['product'] = product
            aggregation[key]['software_component'] = software_component
            aggregation[key]['commercial_freeware'] = commercial_freeware

        # Increment count
        aggregation[key]['count'] += 1

    # Convert to output format
    results = []
    for key, data in aggregation.items():
        publisher, component, version = key
        product = data['product']
        software_component = data['software_component']

        # Get vulnerability metrics using the product
        metrics = get_java_vulnerability_metrics(product)

        results.append(
            {
                'publisher': publisher,
                'component': component,
                'version': version,
                'commercial_freeware': data['commercial_freeware'],
                'count': data['count'],
                'metrics': metrics,
            },
        )

    # Sort by count descending
    results.sort(key=lambda x: x['count'], reverse=True)

    return results


# %%


# %%
def get_installation_count_formula(classifications):
    """Generate an Excel formula to count Java installations from the Java Configuration sheet.

    Uses COUNTIFS with ROW() function for dynamic row references.

    Args:
        classifications: List of classifications to filter by (e.g., ['workstation', 'vdi'])

    Returns:
        str: Excel formula string that counts installations matching the criteria
    """
    # Hardcoded column references for Java Configuration sheet
    # Classification: Column O, Publisher: Column R, Component: Column X, Version: Column Y
    classification_range = "'Java Configuration'!$P$7:$P$1048576"
    publisher_range = "'Java Configuration'!$S$7:$S$1048576"
    component_range = "'Java Configuration'!$V$7:$V$1048576"
    version_range = "'Java Configuration'!$W$7:$W$1048576"

    # Hardcoded columns for current sheet (where formula will be placed)
    # Publisher: Column B, Component: Column C, Version: Column D
    publisher_column = '$B'
    component_column = '$C'
    version_column = '$D'

    # Generate formula based on classification type
    if 'workstation' in classifications or 'vdi' in classifications:
        # Counts workstations and VDIs
        formula = f"""=IF(@INDIRECT("{publisher_column}"&ROW())="",COUNTIFS({classification_range},"workstation",{publisher_range},"",{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW()))+COUNTIFS({classification_range},"vdi",{publisher_range},"",{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW())),COUNTIFS({classification_range},"workstation",{publisher_range},@INDIRECT("{publisher_column}"&ROW()),{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW()))+COUNTIFS({classification_range},"vdi",{publisher_range},@INDIRECT("{publisher_column}"&ROW()),{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW())))"""
    else:
        # Counts servers and unclassified
        formula = f"""=IF(@INDIRECT("{publisher_column}"&ROW())="",COUNTIFS({classification_range},"server",{publisher_range},"",{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW()))+COUNTIFS({classification_range},"unclassified",{publisher_range},"",{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW())),COUNTIFS({classification_range},"server",{publisher_range},@INDIRECT("{publisher_column}"&ROW()),{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW()))+COUNTIFS({classification_range},"unclassified",{publisher_range},@INDIRECT("{publisher_column}"&ROW()),{component_range},@INDIRECT("{component_column}"&ROW()),{version_range},@INDIRECT("{version_column}"&ROW())))"""
    return formula


def get_java_vulnerabilities_overview_view(
    classifications,
    sheet_name,
    java_config_sheet=None,
    java_config_column_indexes=None,
):
    """Generate the view data for a single sheet in the report.

    Args:
        classifications: List of classification strings
        sheet_name: Name of the sheet (for logging)
        java_config_sheet: Optional CustomWorksheet for Java Configuration sheet (for formulas in unified report)
        java_config_column_indexes: Optional column indexes mapping (for formulas in unified report)

    Returns:
        Dictionary with 'data' and 'header' keys for ExcelReport
    """
    # Determine if we should use formulas or static values
    use_formulas = java_config_sheet is not None and java_config_column_indexes is not None

    # Collect static data (used when generating standalone report or as fallback, or for other fields)
    components = collect_java_components_by_classification(classifications)

    # Create header
    header = [
        ReportField('Publisher', comment='Publisher/Vendor of the Java component'),
        ReportField('Component', comment='Name of the Java component'),
        ReportField('Version', comment='Version Java component'),
        ReportField(
            'Commercial/Freeware',
            comment='Licensing classification: Commercial (OTN, Commercial Feature) or Freeware (BCLA, NFTC)',
        ),
        ReportField('Number of Installations', comment='Total number of installations found across all machines'),
        ReportField('Total', comment='Total number of vulnerabilities found for this Java component'),
        ReportField(
            'Max V2 Base',
            comment='Maximum CVSS v2 base score among all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Max V2 Impact',
            comment='Maximum CVSS v2 impact subscore among all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Max V2 Exploitability',
            comment='Maximum CVSS v2 exploitability subscore among all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Mean V2 Base',
            comment='Mean CVSS v2 base score across all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Mean V2 Impact',
            comment='Mean CVSS v2 impact subscore across all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Mean V2 Exploitability',
            comment='Mean CVSS v2 exploitability subscore across all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
        ReportField(
            'Max V3 Base',
            comment='Maximum CVSS v3 base score among all vulnerabilities. Please refer to the Software Compliance Overview for an explanation of this metric.',
        ),
    ]

    # Create data rows
    data = []
    for component in components:
        metrics = component['metrics']

        # Generate formula or use static value for installation count
        if use_formulas:
            installation_count_value = get_installation_count_formula(classifications)
        else:
            installation_count_value = component['count']

        row = [
            ReportField('Publisher', value=component['publisher'], required=False),
            ReportField('Component', value=component['component'], required=False),
            ReportField('Version', value=component['version'], required=False),
            ReportField('Commercial/Freeware', value=component['commercial_freeware'], required=False),
            ReportField('Number of Installations', value=installation_count_value, required=False),
            ReportField('Total', value=metrics['total'], required=False),
            ReportField('Max V2 Base', value=metrics['max_v2_base'], required=False),
            ReportField('Max V2 Impact', value=metrics['max_v2_impact'], required=False),
            ReportField('Max V2 Exploitability', value=metrics['max_v2_exploitability'], required=False),
            ReportField('Mean V2 Base', value=metrics['mean_v2_base'], required=False),
            ReportField('Mean V2 Impact', value=metrics['mean_v2_impact'], required=False),
            ReportField('Mean V2 Exploitability', value=metrics['mean_v2_exploitability'], required=False),
            ReportField('Max V3 Base', value=metrics['max_v3_base'], required=False),
        ]
        data.append(row)

    return {
        'data': data,
        'header': header,
    }


# %%
def generate_java_vulnerabilities_overview_report():
    """Generate the complete Java Vulnerabilities Overview report with two tabs."""
    with ExcelReport('6_java_vulnerabilities_overview.xlsx') as report:
        # Tab 1: Workstations + VDIs
        report.add_styled_data_sheet(
            **get_java_vulnerabilities_overview_view(
                ['workstation', 'vdi', 'unclassified'],
                'Vulnerability Overview - WS+VDI',
            ),
            name='Vulnerability Overview - WS+VDI',
        )

        # Tab 2: Servers + Unknown
        report.add_styled_data_sheet(
            **get_java_vulnerabilities_overview_view(
                ['server', 'unclassified'],
                'Vulnerability Overview - Server',
            ),
            name='Vulnerability Overview - Server',
        )


# %%
def run(*args):
    """Main entry point for the task."""
    # Generate data for both tabs
    ws_vdi_report = get_java_vulnerabilities_overview_view(
        ['workstation', 'vdi', 'unclassified'],
        'Vulnerability Overview - WS+VDI',
    )
    server_report = get_java_vulnerabilities_overview_view(
        ['server', 'unclassified'],
        'Vulnerability Overview - Server',
    )

    generate_java_vulnerabilities_overview_report()

    return {
        'file~6_java_vulnerabilities_overview.xlsx': True,
        'java_vulnerability_ws_vdi_report': ws_vdi_report,
        'java_vulnerability_server_report': server_report,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
