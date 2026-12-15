# %%
import logging
import statistics

from zae_data_models import infrastructure, products
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.vulnerabilities import cve_database

from augmentation import utils
from identification import classifier
from identification.utils import create_machine_type_map
from inventory.products import ProductName
from shared import consolidated_paths as paths
from transformations import base_validators, lookup_tables

logger = logging.getLogger('zae')

# %%
INPUT = ['identification']
OUTPUT = ['file~5_fmw_details.xlsx']

# %%
TYPE_MAPPING = {
    # TODO: for components from server-start elements it should be 'Running Process'
    'all_java_installations': 'SNOW Collection',
    'am_data': 'HPUD Collection',
    'ansible_software': 'Ansible Collection',
    'application_transparency_report': 'FNMS Collection',
    'applications_per_computer': 'SNOW Collection',
    'apps_devices': 'FNMS Collection',
    'comps': 'FMW Script: Component',
    'config': 'FMW Script: Component',
    'domain_registry': 'FMW Script: Component',
    'files_per_computer': 'SNOW Collection',
    'generic': 'Non-Standard Data',
    'info': 'FMW Script: Running Process',
    'java_installations': 'SoftwareOne Java Script',
    'mwcollection': 'FMW Script: File',
    'opmn': 'FMW Script: Component',
    'oracle_java_worksheet': 'FNMS Collection',
    'registry': 'FMW Script: Component',
    'v_add_remove_programs': 'SCCM Collection',
    'v_gs_software_file': 'SCCM Collection',
    'v_gs_software_product': 'SCCM Collection',
}


# %%
def get_application_products(machine, software_component):
    path_to_application_via_wbl_domain = paths.ConsolidatedSoftwareComponent.to_application_via_wbl_domain
    path_to_application_via_ias_instance = paths.ConsolidatedSoftwareComponent.to_application_via_ias_instance
    path_to_application_via_uses = paths.ConsolidatedSoftwareComponent.to_application_via_uses
    path_to_machine_id = paths.ConsolidatedSoftwareComponent.to_abstract_machine_id

    return [
        get_software_product(component)
        for component in [
            *db.get_related(
                software_component,
                path_to_application_via_wbl_domain,
                **{
                    path_to_machine_id: machine._id,
                    'type': SoftwareComponentType.APPLICATION,
                },
            ),
            *db.get_related(
                software_component,
                path_to_application_via_ias_instance,
                **{
                    path_to_machine_id: machine._id,
                    'type': SoftwareComponentType.APPLICATION,
                },
            ),
            *db.get_related(
                software_component,
                path_to_application_via_uses,
                **{
                    path_to_machine_id: machine._id,
                    'type__in': (
                        SoftwareComponentType.APPLICATION,
                        SoftwareComponentType.MIDDLEWARE,
                        SoftwareComponentType.DATABASE,
                        SoftwareComponentType.OPERATING_SYSTEM,
                        SoftwareComponentType.OTHER,
                        None,
                    ),
                },
            ),
        ]
    ]


# %%
def get_software_product(software_component):
    path_to_software_product = paths.ConsolidatedSoftwareComponent.to_product
    try:
        return db.get_one_related(software_component, path_to_software_product)
    except ObjectDoesNotExist:
        return None


def get_last_scanned_date(machine):
    """Get the most recent scan date from all sources (inventory, SNOW, and SoftwareOne)."""
    all_dates = []

    # Get inventory dates
    path_to_last_inventory_date = paths.ConsolidatedAbstractMachine.to_fnms_inventory_device
    try:
        last_inventory_date_objects = db.get_related_iter(
            machine,
            path_to_last_inventory_date,
        )

        # Extract and parse all inventory dates
        for last_inventory_date_object in last_inventory_date_objects:
            if getattr(last_inventory_date_object, 'last_inventory_date', None):
                parsed_date = base_validators.parse_datetime(last_inventory_date_object.last_inventory_date)
                if parsed_date:
                    all_dates.append(parsed_date)

    except ObjectDoesNotExist:
        pass  # No inventory data found

    # Get SNOW AllComputers last scanned date
    path_to_last_scanned_date_all_computers = paths.ConsolidatedAbstractMachine.to_snow_all_computers
    try:
        last_scanned_date = db.get_one_related(
            machine,
            path_to_last_scanned_date_all_computers,
        )

        if last_scanned_date and last_scanned_date.last_scanned:
            parsed_date = base_validators.parse_datetime(last_scanned_date.last_scanned)
            if parsed_date:
                all_dates.append(parsed_date)

    except ObjectDoesNotExist:
        pass  # No SNOW AllComputers data found

    # Get SNOW FilesPerComputer last scanned date
    path_to_last_scanned_date_files_per_computer = paths.ConsolidatedAbstractMachine.to_snow_files_per_computer
    try:
        files_per_computer = db.get_related_iter(
            machine,
            path_to_last_scanned_date_files_per_computer,
        )

        # Extract and parse all last scanned dates from FilesPerComputer
        for file_per_computer in files_per_computer:
            if getattr(file_per_computer, 'last_scanned', None):
                parsed_date = base_validators.parse_datetime(file_per_computer.last_scanned)
                if parsed_date:
                    all_dates.append(parsed_date)

    except ObjectDoesNotExist:
        pass  # No SNOW FilesPerComputer data found

    # Get SNOW AllJavaInstallations scan dates
    path_to_all_java_installations = paths.ConsolidatedAbstractMachine.to_snow_all_java_installations
    try:
        all_java_installations = db.get_related_iter(
            machine,
            path_to_all_java_installations,
        )

        # Extract and parse all scan dates from AllJavaInstallations
        for java_installation in all_java_installations:
            # Check agent_scan_date
            if getattr(java_installation, 'agent_scan_date', None):
                parsed_date = base_validators.parse_datetime(java_installation.agent_scan_date)
                if parsed_date:
                    all_dates.append(parsed_date)
            # Check java_scanner_scan_date
            if getattr(java_installation, 'java_scanner_scan_date', None):
                parsed_date = base_validators.parse_datetime(java_installation.java_scanner_scan_date)
                if parsed_date:
                    all_dates.append(parsed_date)

    except ObjectDoesNotExist:
        pass  # No SNOW AllJavaInstallations data found

    # Get SoftwareOne Script Java collection date
    path_to_collection_date = paths.ConsolidatedAbstractMachine.to_swo_java_installations
    try:
        java_installations = db.get_related_iter(
            machine,
            path_to_collection_date,
        )

        # Extract and parse all collection dates
        for java_installation in java_installations:
            if getattr(java_installation, 'collection_date', None):
                # Extract just the date part (YYYY-MM-DD) from any format
                collection_date_str = str(java_installation.collection_date)

                # Skip dates with the ~0,4-~4,2-~6,2 format
                if '~' in collection_date_str:
                    continue

                # Extract the first 10 characters which should always be YYYY-MM-DD
                if len(collection_date_str) >= 10:
                    date_part = collection_date_str[:10]
                    parsed_date = base_validators.parse_datetime(date_part)
                    if parsed_date:
                        all_dates.append(parsed_date)

    except ObjectDoesNotExist:
        pass  # No SoftwareOne data found

    # Return the most recent date from all sources
    if all_dates:
        most_recent_date = max(all_dates)
        return most_recent_date.strftime('%Y-%m-%d')
    else:
        return None


# %%
JAVA_BCLA_PROFILE = {
    'java virtual machine',
    'javafx runtime',
    'javafx scene builder',
    'javafx software development kit',
    'javafx',
}
JAVA_OTN_PROFILE = {
    ProductName.JAVA_PLATFORM.value,
    ProductName.JDK.value,
    ProductName.JRE.value,
    ProductName.JROCKIT.value,
    ProductName.JROCKIT_JDK.value,
    ProductName.JROCKIT_JRE.value,
}
JAVA_COMMERCIAL_FEATURES = {
    ProductName.JAVA_AMC_AGENT.value,
    ProductName.JAVA_FLIGHT_RECORDER.value,
    ProductName.JAVA_MISSION_CONTROL.value,
    ProductName.JAVA_USAGE_TRACKER.value,
    ProductName.JAVA_UNLOCK_COMMERCIAL_FEATURES.value,
    ProductName.JDK_MISSION_CONTROL.value,
}
VALID_PUBLISHERS = {'oracle', 'sun', None}


# %%
def get_java_profile(product, software_component, classification):
    if software_component.name in JAVA_BCLA_PROFILE and software_component.publisher in VALID_PUBLISHERS:
        java_profile = 'BCLA'
    elif product and product.name in JAVA_OTN_PROFILE and software_component.publisher in VALID_PUBLISHERS:
        if software_component.version is None or classification == 'commercial':
            java_profile = 'OTN'
        else:
            version = lookup_tables.oracle_java.VERSIONS.get(
                software_component.version,
                'version not in oracle_java.VERSIONS',
            )
            java_profile = version
    elif product and product.name in JAVA_COMMERCIAL_FEATURES and software_component.publisher in VALID_PUBLISHERS:
        java_profile = 'Commercial Feature'
    else:
        java_profile = ''

    return java_profile


# %%
def get_java_product_classification(fnms_application, java_profile):
    """Determine product classification based on FNMS application data and Java profile.

    Args:
        fnms_application: FNMS application object with classification attribute
        java_profile: Java profile string ('OTN', 'Commercial Feature', 'BCLA', 'NFTC', etc.)

    Returns:
        str: Product classification ('Commercial', 'Freeware', or fnms classification)
    """
    # First priority: Use FNMS application classification if available
    if fnms_application and getattr(fnms_application, 'classification', None):
        return fnms_application.classification

    # Second priority: Check Java profile for commercial usage
    if java_profile in ['OTN', 'Commercial Feature']:
        return 'Commercial'

    # Third priority: Check Java profile for freeware usage
    if java_profile in ['BCLA', 'NFTC']:
        return 'Freeware'

    # Fallback: Return None if no classification can be determined
    return None


# %%
@registered_lru_cache
def java_product_cvss_mapping():
    java_products = db.filter(
        products.SoftwareProduct,
        name__in=(
            ProductName.JAVA_PLATFORM.value,
            ProductName.JAVA_VM.value,
            ProductName.JDK.value,
            ProductName.JRE.value,
            ProductName.JROCKIT.value,
            ProductName.JROCKIT_JDK.value,
            ProductName.JROCKIT_JRE.value,
            ProductName.JAVA_FX.value,
            ProductName.JAVA_FX_SCENE_BUILDER.value,
        ),
        publisher__regex='(sun|oracle|^$)',
    )
    # Map names to CPE convention
    for java_product in java_products:
        # Treat None publisher as 'oracle' for CVE lookups
        if java_product.publisher is None:
            java_product.publisher = 'oracle'
        # The order of replacements is important
        java_product.name = (
            java_product.name.replace(ProductName.JROCKIT_JDK.value, 'jrockit')
            .replace(ProductName.JROCKIT_JRE.value, 'jrockit')
            .replace(ProductName.JROCKIT.value, 'jrockit')
            .replace(ProductName.JDK.value, 'jdk')
            .replace(ProductName.JRE.value, 'jre')
            .replace(ProductName.JAVA_VM.value, 'jre')
            .replace(ProductName.JAVA_PLATFORM.value, 'jdk')
            .replace(ProductName.JAVA_FX.value, 'javafx')
            .replace(ProductName.JAVA_FX_SCENE_BUILDER.value, 'javafx scene builder')
        )
    product_cvss_mapping = cve_database.find_cves_for_package(java_products)
    return product_cvss_mapping


# %%
def get_java_vulnerabilities(product):
    cvss_scores = java_product_cvss_mapping().get(product)

    if not cvss_scores:
        return []

    max_v2_base = max((float(cvss.v2_base) for cvss in cvss_scores if cvss.v2_base), default=None)
    max_v2_impact = max((float(cvss.v2_impact) for cvss in cvss_scores if cvss.v2_impact), default=None)
    max_v2_exploitability = max(
        (float(cvss.v2_exploitability) for cvss in cvss_scores if cvss.v2_exploitability),
        default=None,
    )
    try:
        mean_v2_base = round(statistics.mean(float(cvss.v2_base) for cvss in cvss_scores if cvss.v2_base), 1)
        mean_v2_impact = round(statistics.mean(float(cvss.v2_impact) for cvss in cvss_scores if cvss.v2_impact), 1)
        mean_v2_exploitability = round(
            statistics.mean(float(cvss.v2_exploitability) for cvss in cvss_scores if cvss.v2_exploitability),
            1,
        )
    except statistics.StatisticsError:
        mean_v2_base = None
        mean_v2_impact = None
        mean_v2_exploitability = None
    max_v3_base = max((float(cvss.v3_base) for cvss in cvss_scores if cvss.v3_base), default=None)
    return [
        ReportGroup(
            'Vulnerabilities',
            ReportField('Total', value=len(cvss_scores)),
            ReportField('Max V2 Base', value=max_v2_base),
            ReportField('Max V2 Impact', value=max_v2_impact),
            ReportField('Max V2 Exploitability', value=max_v2_exploitability),
            ReportField('Mean V2 Base', value=mean_v2_base),
            ReportField('Mean V2 Impact', value=mean_v2_impact),
            ReportField('Mean V2 Exploitability', value=mean_v2_exploitability),
            ReportField('Max V3 Base', value=max_v3_base),
        ),
    ]


# %%
def get_fmw_details_view(include_java_vulnerabilities=False):
    profiles = {}
    lines = []
    issue_warning = False

    machine_type = create_machine_type_map()
    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        path_to_software_components = paths.ConsolidatedAbstractMachine.to_software_component

        # Select related paths
        path_to_evidence_files = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA
        path_to_evidence_sets = paths.TO_EVIDENCE_SET_VIA_RAW_DATA
        # product
        path_to_software_product = paths.ConsolidatedSoftwareComponent.to_product
        # targets
        path_to_wbl_cluster = paths.ConsolidatedSoftwareComponent.to_wbl_cluster
        path_to_wbl_instance = paths.ConsolidatedSoftwareComponent.to_wbl_instance
        # instances
        path_has_wbl_domain = paths.ConsolidatedSoftwareComponent.to_wbl_domain
        path_has_ias_instance = paths.ConsolidatedSoftwareComponent.to_ias_instance
        path_is_allocated_to_wbl_domain = paths.ConsolidatedSoftwareComponent.to_wbl_domain_via_is_allocated_to
        path_is_allocated_to_ias_instance = paths.ConsolidatedSoftwareComponent.to_ias_instance_via_is_allocated_to
        path_to_fnms_application = paths.ConsolidatedSoftwareComponent.to_fnms_application

        path_to_swo_script = paths.ConsolidatedAbstractMachine.to_swo_java_installations
        path_to_files_per_computer = paths.ConsolidatedAbstractMachine.to_snow_files_per_computer
        path_to_all_java_installations = paths.ConsolidatedAbstractMachine.to_snow_all_java_installations
        path_to_java_worksheet = paths.ConsolidatedSoftwareComponent.to_fnms_oracle_java_worksheet
        path_to_application_transparency = paths.ConsolidatedSoftwareComponent.to_fnms_evidence_properties
        path_to_v_gs_software_file = paths.ConsolidatedSoftwareComponent.to_sccm_v_gs_software_file
        path_to_generic_file = paths.ConsolidatedSoftwareComponent.to_generic_file
        path_to_generic_software_component = paths.ConsolidatedSoftwareComponent.to_generic_raw_software_component

        path_to_provided_fmw_completeness = paths.ConsolidatedAbstractMachine.to_fmw_completeness
        try:
            provided_fmw_completeness = db.get_one_related(machine, path_to_provided_fmw_completeness)
        except ObjectDoesNotExist:
            provided_fmw_completeness = None

        path_to_resource_id_software_product = paths.ConsolidatedSoftwareComponent.to_sccm_v_gs_software_product
        path_to_resource_id_add_remove_programs = paths.ConsolidatedSoftwareComponent.to_sccm_v_add_remove_programs

        path_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine
        path_to_cpu = paths.ConsolidatedAbstractMachine.to_cpu
        path_to_tag = paths.TO_TAG
        bu_tags = db.get_related(
            machine,
            path_to_tag,
            key='business_unit',
        )

        try:
            physical_machine = db.get_one_related(machine, path_to_physical_machine)
        except ObjectDoesNotExist:
            physical_machine = None

        try:
            processor_type = db.get_one_related(
                machine,
                path_to_cpu,
            )
        except ObjectDoesNotExist:
            processor_type = None

        threads = None

        if physical_machine and processor_type and physical_machine.number_of_cpus and processor_type.number_of_cores:
            # Use threads_per_core if available, otherwise assume hyperthreading (2 threads per core)
            threads_per_core = processor_type.threads_per_core or 2
            threads = physical_machine.number_of_cpus * processor_type.number_of_cores * threads_per_core

        try:
            operating_system = db.get_one_related(
                machine,
                path_to_software_components,
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
        except ObjectDoesNotExist:
            operating_system = None

        software_components = db.get_related_iter(
            machine,
            path_to_software_components,
            select_related=(
                path_to_evidence_files,
                path_to_evidence_sets,
                path_to_software_product,
                path_to_wbl_cluster,
                path_to_wbl_instance,
                path_has_wbl_domain,
                path_has_ias_instance,
                path_is_allocated_to_wbl_domain,
                path_is_allocated_to_ias_instance,
                path_to_fnms_application,
                path_to_swo_script,
                path_to_files_per_computer,
                path_to_all_java_installations,
                path_to_v_gs_software_file,
                path_to_java_worksheet,
                path_to_application_transparency,
                path_to_generic_file,
                path_to_generic_software_component,
            ),
            type__in=(
                SoftwareComponentType.APPLICATION,
                SoftwareComponentType.MIDDLEWARE,
                SoftwareComponentType.OTHER,
                None,
            ),
            # Include only components that have an associated product
            **{path_to_software_product: True},
        )

        products_on_machine = set()

        sub_lines = []

        for software_component in software_components:
            evidence_files = software_component._related[path_to_evidence_files]
            evidence_sets = software_component._related[path_to_evidence_sets]

            product = software_component._related[path_to_software_product][0]
            try:
                license = db.get_one_related(
                    product,
                    path_to_software_product,
                    select_related=[path_to_software_product],
                )
                try:
                    including_product_names = [
                        f'{product.name} {product.edition}' if product.edition else product.name
                        for product in license._related[path_to_software_product]
                    ]
                except ObjectDoesNotExist:
                    including_product_names = []
            except ObjectDoesNotExist:
                license = None
                including_product_names = []

            targets = [
                *software_component._related[path_to_wbl_cluster],
                *software_component._related[path_to_wbl_instance],
            ]
            instances = [
                *[domain.name for domain in software_component._related[path_has_wbl_domain]],
                *[instance.id for instance in software_component._related[path_has_ias_instance]],
                *[domain.name for domain in software_component._related[path_is_allocated_to_wbl_domain]],
                *[instance.id for instance in software_component._related[path_is_allocated_to_ias_instance]],
            ]
            applications = get_application_products(machine, software_component)

            if None in instances:
                issue_warning = True

            classification = None

            installation_paths = []
            paths_to_installation_paths = [
                (path_to_swo_script, 'java_installation_path'),
                (path_to_files_per_computer, 'file_path'),
                (path_to_all_java_installations, 'home_path'),
                (path_to_java_worksheet, 'installation_path'),
                (path_to_application_transparency, 'installation_path'),
                (path_to_v_gs_software_file, 'file_path'),
                (path_to_generic_software_component, 'path'),
            ]

            for path, attr in paths_to_installation_paths:
                if software_component._related[path]:
                    related_installation_paths = software_component._related[path]
                    for related_installation_path in related_installation_paths:
                        installation_path = getattr(related_installation_path, attr, None)
                        if installation_path and installation_path not in installation_paths:
                            installation_paths.append(installation_path)

            if software_component._related[path_to_fnms_application]:
                fnms_application = software_component._related[path_to_fnms_application][0]
                if fnms_application.classification is not None:
                    classification = fnms_application.classification.lower()
            else:
                fnms_application = None

            java_profile = get_java_profile(product, software_component, classification)

            sub_lines.append(
                {
                    'data': [
                        ReportGroup(
                            'Licensable Product',
                            ReportField('Java Profile', value=java_profile),
                            ReportField(
                                'Product Classification',
                                value=get_java_product_classification(fnms_application, java_profile),
                            ),
                            ReportField('Publisher', software_component, 'publisher'),
                            # Value overwritten below
                            ReportField('Product Suggestions', value=None),
                            ReportField(
                                'Name',
                                license,
                                'name',
                                value=(
                                    (f'{license.name} {license.edition}' if license.edition else license.name)
                                    if license
                                    else None
                                ),
                            ),
                            ReportField('Included Product of', value=', '.join(sorted(including_product_names))),
                            ReportField('Group', software_component, 'type'),
                        ),
                        ReportGroup(
                            'Software Components',
                            ReportField('Normalized Component', product, 'name'),
                            ReportField('Component', software_component, 'name'),
                            ReportField('Version', software_component, 'version'),
                            ReportField('Edition', product, 'edition'),
                            ReportField(
                                'Installation Path',
                                value='\n'.join(sorted(installation_paths)),
                            ),
                            ReportField(
                                'WebLogic Deployment Targets',
                                value=', '.join(sorted(target.name for target in targets)),
                            ),
                            ReportField(
                                'Instance',
                                value=', '.join(sorted(instance for instance in instances if instance)),
                            ),
                        ),
                        ReportField('Last Scan Date', value=get_last_scanned_date(machine)),
                        ReportGroup(
                            'Source',
                            ReportField(
                                'Evidence Type',
                                value=', '.join(
                                    sorted(
                                        {
                                            TYPE_MAPPING.get(
                                                evidence_file.identified_type,
                                                evidence_file.identified_type,
                                            )
                                            for evidence_file in evidence_files
                                        },
                                    ),
                                ),
                            ),
                            ReportField(
                                'Evidence File',
                                value=', '.join(sorted({evidence_file.name for evidence_file in evidence_files})),
                            ),
                            ReportField(
                                'File Path',
                                value='\n'.join(
                                    sorted(
                                        {
                                            file.path
                                            for file in software_component._related[path_to_generic_file]
                                            if file.path
                                        },
                                    ),
                                ),
                            ),
                            ReportField(
                                'Evidence Set',
                                value=', '.join(sorted({evidence_set.name for evidence_set in evidence_sets})),
                            ),
                        ),
                        ReportGroup(
                            'Related Application',
                            ReportField(
                                'Publisher',
                                value=', '.join(
                                    sorted(
                                        {
                                            application.publisher
                                            for application in applications
                                            if application and application.publisher
                                        },
                                    ),
                                ),
                            ),
                            ReportField(
                                'Name',
                                value=', '.join(
                                    sorted({application.name for application in applications if application}),
                                ),
                            ),
                            ReportField(
                                'Version',
                                value=', '.join(
                                    sorted(
                                        {
                                            application.version
                                            for application in applications
                                            if application and application.version
                                        },
                                    ),
                                ),
                            ),
                        ),
                        ReportField('Comments', product, 'customer_note'),
                        ReportField('Internal Note', product, 'internal_note'),
                        ReportField('Mapping Reliability', product, '_reliability'),
                        *(get_java_vulnerabilities(product) if include_java_vulnerabilities else []),
                    ],
                },
            )

            products_on_machine.add(product)

        product_data = classifier.create_data(products_on_machine)
        try:
            profile = profiles[tuple(product_data)]
        except KeyError:
            profile = str(len(profiles) + 1)
            profiles[tuple(product_data)] = profile

        known_combination, licenses, probabilities = classifier.get_licenses_for_products(products_on_machine)

        if known_combination:
            licensable_product_names = ', '.join(licenses)
        else:
            licensable_product_names = '*' + ', '.join(
                f'{license} ({int(probability)}%)' for license, probability in zip(licenses, probabilities, strict=True)
            )
        for sub_line in sub_lines:
            sub_line['data'][0].fields[3].value = licensable_product_names

        if sub_lines:
            # make a machine's name its resource id if it doesn't have a name
            if machine.name is None:
                found_resource = db.get_related(
                    software_component,
                    path_to_resource_id_software_product,
                ) or db.get_related(software_component, path_to_resource_id_add_remove_programs)
                if found_resource:
                    machine.name = found_resource[0].resource_id

            lines.append(
                {
                    'data': [
                        ReportField('Machine', machine, 'name'),
                        ReportField('Domain Name', machine, 'domain_name'),
                        ReportField('IP Address', machine, 'ip_address'),
                        ReportField('Machine Name', machine, 'hostname'),
                        ReportField(
                            'Operating System',
                            value=' '.join(
                                filter(
                                    None,
                                    [
                                        operating_system.name,
                                        operating_system.edition,
                                        operating_system.version,
                                    ],
                                ),
                            )
                            if operating_system
                            else '',
                        ),
                        ReportField(
                            'Processor Type',
                            value=' '.join(
                                filter(
                                    None,
                                    [
                                        processor_type.manufacturer,
                                        processor_type.family,
                                        processor_type.model,
                                    ],
                                ),
                            )
                            if processor_type
                            else '',
                        ),
                        ReportField('OS Bitness', value=operating_system.bitness if operating_system else ''),
                        ReportField(
                            'Number of Logical Processors',
                            value=threads if physical_machine else machine.number_of_logical_processors,
                        ),
                        ReportField('UUID', machine, 'uuid'),
                        ReportField('VM Name', machine, 'vm_name'),
                        ReportField('Machine Type', value=machine_type[machine]),
                        ReportField(
                            'Environment Designation',
                            value=provided_fmw_completeness.env if provided_fmw_completeness else ' ',
                        ),
                        ReportField(
                            'Business Unit',
                            value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                        ),
                        ReportField('Classification', value=utils.machine_classifier(machine)),
                        ReportField('Machine Profile', value=profile),
                    ],
                    'children': sub_lines,
                },
            )
    if issue_warning:
        logger.warning('Encountered domain without a name or instance without an id')

    header = [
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
        ReportField('Machine Profile'),
        ReportGroup(
            'Licensable Product',
            ReportField('Java Profile'),
            ReportField('Product Classification'),
            ReportField('Publisher'),
            ReportField('Product Suggestions'),
            ReportField('Name'),
            ReportField('Included Product of'),
            ReportField('Group'),
        ),
        ReportGroup(
            'Software Components',
            ReportField('Normalized Component'),
            ReportField('Component'),
            ReportField('Version'),
            ReportField('Edition'),
            ReportField('Installation Path'),
            ReportField('WebLogic Deployment Targets'),
            ReportField('Instance'),
        ),
        ReportGroup(
            'Related Application',
            ReportField('Publisher'),
            ReportField('Name'),
            ReportField('Version'),
        ),
        ReportField('Comments', required=False),
        ReportField('Internal Note', required=False),
        ReportField('Mapping Reliability'),
        ReportGroup(
            'Source',
            ReportField('Evidence Type'),
            ReportField('Evidence File'),
            ReportField('File Path'),
            ReportField('Evidence Set'),
        ),
        *(
            [
                ReportGroup(
                    'Vulnerabilities',
                    ReportField('Total'),
                    ReportField('Max V2 Base'),
                    ReportField('Max V2 Impact'),
                    ReportField('Max V2 Exploitability'),
                    ReportField('Mean V2 Base'),
                    ReportField('Mean V2 Impact'),
                    ReportField('Mean V2 Exploitability'),
                    ReportField('Max V3 Base'),
                ),
            ]
            if include_java_vulnerabilities
            else []
        ),
    ]

    column_groups = [
        (('Domain Name',), ('VM Name',)),
        (('Related Application', 'Publisher'), ('Related Application', 'Version')),
        (('Source', 'Evidence Type'), ('Source', 'Evidence Set')),
    ]

    return {'data': lines, 'header': header, 'column_groups': column_groups}


# %%
def generate_fmw_details_report():
    with ExcelReport('5_fmw_details.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_fmw_details_view(),
            name='Middleware Configuration',
        )


def run(*args):
    generate_fmw_details_report()
    return {'file~5_fmw_details.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
