# %%
import math

from itertools import groupby
from operator import itemgetter

from zae_data_models import infrastructure, licensing, products, tangible

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField
from taskrunner.task_utils.utils import registered_lru_cache

from identification.reports.software_deployment_details import EXCLUDED_MIDDLEWARE_PRODUCTS, get_quantity_formula
from inventory.licenses import License
from inventory.products import ProductName
from licensing.metrics import DEFAULT_METRIC_CATEGORY, Metric, MetricCategory, get_metric
from licensing.quantifiers import get_quantifier
from licensing.reports import violations
from shared import consolidated_paths as paths

# %%
INPUT = ['quantifications', 'generate_reports']
OUTPUT = ['file~7_required_licenses.xlsx']

# %%
ORACLE_DB_OPTIONS = (
    ProductName.ORACLE_DB_OPTION_ACTIVE_DATA_GUARD.value,
    ProductName.ORACLE_DB_OPTION_ADVANCED_ANALYTICS.value,
    ProductName.ORACLE_DB_OPTION_ADVANCED_COMPRESSION.value,
    ProductName.ORACLE_DB_OPTION_ADVANCED_SECURITY.value,
    ProductName.ORACLE_DB_OPTION_DATABASE_IN_MEMORY.value,
    ProductName.ORACLE_DB_OPTION_DATABASE_VAULT.value,
    ProductName.ORACLE_DB_OPTION_LABEL_SECURITY.value,
    ProductName.ORACLE_DB_OPTION_MULTITENANT.value,
    ProductName.ORACLE_DB_OPTION_OLAP.value,
    ProductName.ORACLE_DB_OPTION_PARTITIONING.value,
    ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_CLUSTERS.value,
    ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_TESTING.value,
    ProductName.ORACLE_DB_OPTION_SPATIAL_AND_GRAPH.value,
)

ORACLE_EM_PACKS = (
    ProductName.ORACLE_EM_PACK_CHANGE_MANAGEMENT.value,
    ProductName.ORACLE_EM_PACK_CLOUD_MANAGEMENT.value,
    ProductName.ORACLE_EM_PACK_CONFIG_MANAGEMENT.value,
    ProductName.ORACLE_EM_PACK_DATA_MASKING_SUBSETTING.value,
    ProductName.ORACLE_EM_PACK_DIAGNOSTICS.value,
    ProductName.ORACLE_EM_PACK_LIFECYCLE_MANAGEMENT.value,
    ProductName.ORACLE_EM_PACK_PROVISIONING.value,
    ProductName.ORACLE_EM_PACK_TEST_DATA_MANAGEMENT.value,
    ProductName.ORACLE_EM_PACK_TUNING.value,
)

# %%
PRODUCT_CATEGORIZATION = (
    {
        ProductName.DATABASE.value: {
            'category': 'Database Products',
            'sub-category': '-',
        },
    }
    | {
        option: {
            'category': 'Database Products',
            'sub-category': 'Enterprise Edition Options',
        }
        for option in ORACLE_DB_OPTIONS
    }
    | {
        pack: {
            'category': 'Database Products',
            'sub-category': 'Database Enterprise Management',
        }
        for pack in ORACLE_EM_PACKS
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Oracle Application Servers',
        }
        for product in [
            License.API_G,
            License.BPEL_PM,
            License.COH_EE,
            License.COH_GE,
            License.EP,
            License.ER,
            License.FORM,
            License.GFS,
            License.IAS_EE,
            License.MFT,
            License.OFR,
            License.OSA,
            License.REP,
            License.SOA_NOM,
            License.SR,
            License.TADF,
            License.UBPM_NOM,
            License.WBL_EE,
            License.WBL_I,
            License.WBL_ST,
            License.WT,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'WebLogic Suite Options',
        }
        for product in [
            License.BPEL_PMO,
            License.OSB,
            License.SOA,
            License.UBPM,
            License.WBL_COH_GE,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Application Server Enterprise Management',
        }
        for product in [
            License.COH_MGMT,
            License.CLOUD_MGMT_4FMW,
            License.GG_MGMT,
            License.ODI_MGMT,
            License.SOA_MGMT_EE,
            License.WBL_MGMT_EE,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Application ADAPTERS',
        }
        for product in [
            License.AA_SIEBEL,
            License.AA_JDE,
            License.AA_PSFT,
            License.AA_SAP,
            License.AA_4DDATA_INTEGRATION,
            License.AA_4WB,
            License.B2B_EDI_ADAPTER,
            License.B2B_ROSETTANET_ADAPTER,
            License.B2B_EBXML_ADAPTER,
            License.CDC_ADAPTERS,
            License.CLOUD_ADAPTER,
            License.EBS_ADAPTER,
            License.GG_ADAPTERS,
            License.IA_JDEW,
            License.IA_SAP_R3,
            License.IA_SIEBEL,
            License.MAINFRAME_TPMONITOR_ADAPTERS,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Data Integration Technology',
        }
        for product in [
            License.DSI,
            License.EDQ_AV,
            License.EDQ_AD,
            License.EDQ_BP,
            License.EDQ_P,
            License.EDQ_RTP,
            License.GG_ME,
            License.GG_NO,
            License.GG_ST,
            License.GG_TRS,
            License.GG_VE,
            License.ODI_EE,
            License.ODI_ST,
            License.OEMM,
            License.WBE_ETL,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Tuxedo and ADAPTERS',
        }
        for product in [
            License.MQ,
            License.TSAM_PLUS,
            License.TUX,
            License.TUX_ARW,
            License.TUX_B,
            License.TUX_CICS,
            License.TUX_IMS,
            License.TUX_J,
            License.TUX_JCA,
            License.TUX_MQ,
            License.TUX_SALT,
            License.TUX_SNA,
            License.TUX_TCP,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Application Integration Architecture',
        }
        for product in [
            License.AIA_FP,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Oracle Business Intelligence Technology',
        }
        for product in [
            License.ESSBASE_PLUS,
            License.INFORMATICA,
            License.OAS,
            License.OAS_P,
            License.OAS_SA,
            License.OBI_DA,
            License.OBI_EE,
            License.OBI_FS,
            License.OBI_M,
            License.OBI_MGMT,
            License.OBI_P,
            License.OBI_SA,
            License.OBI_SSM,
            License.OBI_STEE_PLUS,
            License.ODI_4OBI,
            License.OMM_4OBI,
            License.RTD,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'WebCenter Products',
        }
        for product in [
            License.WBC_AF,
            License.WBC_APP_ADAPTER,
            License.WBC_C,
            License.WBC_CA,
            License.WBC_DC,
            License.WBC_EC,
            License.WBC_FR,
            License.WBC_I,
            License.WBC_MGMT,
            License.WBC_P,
            License.WBC_RTC,
            License.WBC_S,
            License.WBC_SSS,
            License.WBC_ST_PLUS,
            License.WBC_S_Mobile,
            License.WBC_S_Mobility,
            License.WBC_UCM,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Identity Management Products',
        }
        for product in [
            License.AM,
            License.AMSP,
            License.DSP,
            License.EISS,
            License.ES,
            License.ESSM,
            License.ESSOSP,
            License.IAMS,
            License.IAMSP,
            License.IDM_MGMT_PLUS,
            License.IF,
            License.IGS,
            License.IM,
            License.IMC,
            License.MSS,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Tools',
        }
        for product in [
            License.PROGRAMMER,
            License.IDS,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Application Specific Technology',
        }
        for product in [
            License.APP_MGMT_4FA,
            License.BPEL_PMO_4OA,
            License.COH_EE_4OA,
            License.GG_4OA,
            License.IAMSP_4OA,
            License.OAS_4OA,
            License.OAS_P_4OA,
            License.ODI_EE_4OA,
            License.SOA_4OA,
            License.UBPM_4OA,
            License.WBC_I_4OA,
            License.WBC_P_4OA,
            License.WBL_ST_4OA,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Application Testing',
        }
        for product in [
            License.OATS,
        ]
    }
    | {
        product.full_name: {
            'category': 'Fusion Middleware Products',
            'sub-category': 'Java Products',
        }
        for product in [
            License.JAVA_SE_S,
            License.JAVA_SE_A,
            License.JAVA_SE_ST,
            License.JAVA_SE_DS,
        ]
    }
)


# %%
@registered_lru_cache
def get_licensable_unit_identifier(metric, key):
    if metric.startswith(
        (
            Metric.PHYSICAL_MACHINE_HOST.name,
            Metric.OVM_X86_STANDALONE_HOST.name,
            Metric.ORACLE_LINUX_KVM_STANDALONE_HOST.name,
            Metric.HYPER_V_STANDALONE_HOST.name,
            Metric.VMWARE_STANDALONE_HOST.name,
            Metric.SOLARIS_ZONE_STANDALONE_HOST.name,
            Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST.name,
        ),
    ):
        # For these metrics we expect only a single abstract machine on the physical machine
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{paths.ConsolidatedAbstractMachine.to_physical_machine_id: key},
            )
        except ObjectDoesNotExist:
            return key
        except MultipleObjectsReturned:
            raise ValueError(
                f"More than one abstract machine linked for metric: '{metric}' to the physical machine for key: '{key}'",
            )

        return machine.hostname

    if metric.startswith(Metric.OVM_SPARC_STANDALONE_HOST.name):
        # For these metrics we expect only a single abstract machine on the physical machine
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{paths.ConsolidatedAbstractMachine.to_physical_machine_id: key},
            )
        except ObjectDoesNotExist:
            return key
        except MultipleObjectsReturned:
            raise ValueError(
                f"More than one abstract machine linked for metric: '{metric}' to the physical machine for key: '{key}'",
            )

        return f'LDOM: {machine.hostname}'

    elif metric.startswith(Metric.OVM_X86_SUB_CAPACITY.name):
        path_to_ovm_configuration = paths.ConsolidatedAbstractMachine.to_managed_ovm_config_id
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{path_to_ovm_configuration: key},
            )
            ovm_configuration = db.get(
                infrastructure.ConsolidatedOvmConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            return key

        return f'{ovm_configuration.cpu_affinity} vcpu range on {machine.hostname}'

    elif metric.startswith(Metric.ORACLE_LINUX_KVM_SUB_CAPACITY.name):
        path_to_kvm_configuration = paths.ConsolidatedAbstractMachine.to_managed_kvm_config_id
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{path_to_kvm_configuration: key},
            )
            kvm_configuration = db.get(
                infrastructure.ConsolidatedKvmConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            return key

        return f'{kvm_configuration.cpu_affinity} vcpu range on {machine.hostname}'

    elif metric.startswith(Metric.OVM_X86_POOL.name):
        # virtual_configuration._id
        return key

    elif metric.startswith(Metric.ORACLE_CLOUD_OCPU.name):
        # cloud_configuration._id
        return key

    elif metric.startswith(Metric.IBM_LPAR_HOST.name):
        # For IBM LPAR multiple abstract machines can be on the same physical machine,
        # however, physical machine should have a serial number.
        physical_machine = db.get(tangible.ConsolidatedPhysicalMachine, _id=key)
        if physical_machine.serial_number:
            return physical_machine.serial_number
        else:
            # cpu_pool_configuration._id
            return key

    elif metric.startswith(Metric.IBM_LPAR_CPU_POOL.name):
        # Currently IBM LPAR always have physical machine (if machine is not physical -
        # metric is not calculated)
        path_to_cpu_pool_configuration = paths.ConsolidatedPhysicalMachine.to_cpu_pool_configuration_id

        physical_machine = db.get(
            tangible.ConsolidatedPhysicalMachine,
            **{path_to_cpu_pool_configuration: key},
        )
        if physical_machine.serial_number:
            return f'Cpu pool: {key} on {physical_machine.serial_number}'
        else:
            # cpu_pool_configuration._id
            return key

    elif metric.startswith(Metric.IBM_LPAR.name):
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{paths.ConsolidatedAbstractMachine.to_lpar_config_id: key},
            )
        except ObjectDoesNotExist:
            # lpar_configuration._id
            return key

        return machine.hostname

    elif metric.startswith(
        (
            Metric.AMAZON_CLOUD_VCPU.name,
            Metric.MICROSOFT_CLOUD_VCPU.name,
            Metric.NONAUTHORISED_CLOUD_VCPU.name,
        ),
    ):
        machine = db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id=key,
        )
        return machine.hostname

    elif metric.startswith(Metric.VMWARE_CLUSTER.name):
        try:
            virtual_configuration = db.get(
                infrastructure.ConsolidatedVirtualConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            # virtual_configuration._id
            return key

        return virtual_configuration.cluster_name

    elif metric.startswith(Metric.VMWARE_VCENTER.name):
        # vcenter_abstract_machine.hostname or
        # vcenter_abstract_machine._id
        return key

    elif metric.startswith(Metric.VMWARE_ALL_VCENTERS.name):
        # all vCenters
        return key

    elif metric.startswith(
        (Metric.OVM_SPARC_SUB_CAPACITY.name, Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY.name),
    ):
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{paths.ConsolidatedAbstractMachine.to_ldom_config_id: key},
            )
            ldom_configuration = db.get(
                infrastructure.ConsolidatedLdomConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            # ldom_configuration._id
            return key

        return f'{ldom_configuration.name} on {machine.hostname}'

    elif metric.startswith(Metric.SOLARIS_CAPPED_ZONE.name):
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{paths.ConsolidatedAbstractMachine.to_zone_config_id: key},
            )
        except ObjectDoesNotExist:
            # zone_configuration._id
            return key

        return f'Solaris zone: {machine.hostname}'

    elif metric.startswith(Metric.SOLARIS_ZONE_PSET.name):
        path_to_pset = paths.ConsolidatedAbstractMachine.to_managed_pset_config_id
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{path_to_pset: key},
            )
            pset = db.get(
                infrastructure.ConsolidatedPsetConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            return key
        # TODO: in case multiple machines are matched, return a set of machine.hostnames
        return f'{pset.name} pset managed by {machine.hostname}'

    elif metric.startswith(Metric.FLOATING_MACHINE_HOST.name):
        machine = db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id=key,
        )
        return machine.hostname

    elif metric.endswith(
        (
            Metric.NUP_CLIENT_5.name,
            Metric.NUP_CLIENT_20.name,
            Metric.NUP_CLIENT_25.name,
            Metric.NUP_CLIENT_50.name,
        ),
    ):
        return 'client'

    elif metric.endswith(Metric.NUP_SERVER_10.name):
        try:
            machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                _id=key,
            )
        except ObjectDoesNotExist:
            return key

        return machine.hostname

    elif metric.startswith(Metric.HARD_PARTITIONED_VM.name):
        machine = db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id=key,
        )
        return machine.hostname

    elif metric.startswith(Metric.SOFT_PARTITIONED_VM.name):
        try:
            virtual_configuration = db.get(
                infrastructure.ConsolidatedVirtualConfiguration,
                _id=key,
            )
        except ObjectDoesNotExist:
            # virtual_configuration._id
            return key

        # In case the host of the soft_partitioned_vm is not part of a cluster the LU is the Host Name
        licensable_unit_identifier = virtual_configuration.cluster_name
        if not licensable_unit_identifier:
            path_to_host_machine = paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component_id

            host_abstract_machine = db.get(
                infrastructure.ConsolidatedAbstractMachine,
                **{path_to_host_machine: key},
            )
            licensable_unit_identifier = host_abstract_machine.name

        return licensable_unit_identifier

    elif metric.startswith(Metric.INDIVIDUAL.name):
        return key

    else:
        raise NotImplementedError(f'Not yet implemented key handling for metric: "{metric}"')


# %%
def group_by_product(level=licensing.QuantificationLevel.VCENTER, path_to_tag=None):
    """Group PROC and NUP required_licenses together by product name, edition, and grouper.

    The PROC and NUP required_licenses are stored separately in ArangoDB.
    Encountered licenses for both are stored in a dict to have access to both for a product.

    Args:
        level: licensing.QuantificationLevel enum which represents the level at which the
            required_licenses should be filtered. Defaults to vCenter level.
        path_to_tag: The path to a ConsolidatedTag so that they can be fetched via
            get_related as part of the software_compliance_overview report.

    Returns:
        dict: dictionary with a tuple consisting of the product name, edition, and grouper as key and
            nested dict as value, which contains the PROC and NUP licenses.

    """
    get_related = {}
    if path_to_tag:
        get_related = {'select_related': [path_to_tag]}

    path_to_consumption = paths.ConsolidatedRequiredLicense.to_consumption
    required_licenses = db.filter_iter(
        licensing.RequiredLicense,
        level=level,
        **get_related,
        **{path_to_consumption: True},
    )

    licenses_by_product = {}

    for required_license in required_licenses:
        product_name = required_license.name
        edition = required_license.edition
        grouper = required_license.grouper
        quantifier = required_license.quantifier
        quantity = required_license.quantity

        if not quantity:
            continue

        if (product_name, edition, grouper) not in licenses_by_product:
            licenses_by_product[(product_name, edition, grouper)] = {
                MetricCategory.PROC: None,
                MetricCategory.NUP: None,
                'allocated_metric': DEFAULT_METRIC_CATEGORY,
            }

        quantification_type = get_quantifier(quantifier).category

        if licenses_by_product[(product_name, edition, grouper)][quantification_type]:
            raise ValueError(
                f'A required_license with the attributes {(product_name, edition, grouper)} already has the '
                f'{quantification_type.name.upper()} quantifier assigned to it.',
            )

        licenses_by_product[(product_name, edition, grouper)][quantification_type] = required_license
        licenses_by_product[(product_name, edition, grouper)]['allocated_metric'] = quantification_type

    return licenses_by_product


# %%
def get_required_license_summary(required_licenses_by_product, sdd_sheet=None, sdd_column_indexes=None):
    lines = []

    # Create a new grouping by (product_name, edition) only, aggregating quantities
    licenses_by_product_edition = {}
    for (product_name, edition, _), grouped_required_licenses in required_licenses_by_product.items():
        key = (product_name, edition)

        if key not in licenses_by_product_edition:
            licenses_by_product_edition[key] = {
                MetricCategory.PROC: None,
                MetricCategory.NUP: None,
                'allocated_metric': grouped_required_licenses['allocated_metric'],
                'quantities': {
                    MetricCategory.PROC: 0,
                    MetricCategory.NUP: 0,
                },
                'publisher': None,
            }

        # Carry over the allocated_metric from any of the grouped licenses
        allocated_metric = grouped_required_licenses['allocated_metric']
        licenses_by_product_edition[key]['allocated_metric'] = allocated_metric

        # Get the required license object and store publisher
        required_license = grouped_required_licenses[allocated_metric]

        # Use NUP if PROC doesn't exist
        if not required_license and grouped_required_licenses[MetricCategory.NUP]:
            required_license = grouped_required_licenses[MetricCategory.NUP]

        if required_license:
            licenses_by_product_edition[key]['publisher'] = required_license.publisher

            # Sum quantities
            if required_license.quantity != math.inf:
                licenses_by_product_edition[key]['quantities'][allocated_metric] += required_license.quantity

    # Generate report rows from the aggregated data
    for (product_name, edition), license_data in licenses_by_product_edition.items():
        allocated_metric = license_data['allocated_metric']

        if license_data['publisher'] is None:
            raise RuntimeError(
                f'Unable to find {allocated_metric.value} quantification for {product_name} {edition}. '
                'Add an entry for it in the licensing/catalog_quantifications.py catalog.',
            )

        metrics = [MetricCategory.PROC.value, MetricCategory.NUP.value] if sdd_sheet else [allocated_metric.value]

        lines.extend(
            [
                ReportField('Publisher', value=license_data['publisher'].title()),
                ReportField(
                    'Product Category (Group)',
                    value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('category', ''),
                ),
                ReportField(
                    'Product Sub-Category',
                    value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('sub-category', ''),
                ),
                ReportField('Product Name', value=product_name.title() if product_name else None),
                ReportField('Version', value='all'),
                ReportField('Edition', value=edition.title() if edition else 'n/a'),
                ReportField(
                    'Metric',
                    value=metric,
                ),
                ReportField(
                    'License Quantity',
                    value=get_quantity_formula(
                        sdd_sheet=sdd_sheet,
                        product=products.SoftwareProduct(name=product_name, edition=edition),
                        column_indexes=sdd_column_indexes,
                        metric_category=metric,
                    )
                    if sdd_sheet
                    else license_data['quantities'].get(allocated_metric, 0)
                    if license_data['quantities'].get(allocated_metric, 0) != math.inf
                    else 'error',
                ),
            ]
            for metric in metrics
        )

    header = [
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Total Number of consumed licenses.'),
    ]

    descriptions = [
        'This overview shows the quantity of licenses required for each product and metric.',
        'Products are categorized by Publisher, Product Category (Group) and Product Sub-Category.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def get_multitenant_databases(related_instance):
    """Get related multitenant databases without including pdb$seed."""
    path_from_instance_to_mulitenant_databases = paths.ConsolidatedDbInstance.to_multitenant_databases
    return db.get_related(
        related_instance,
        path_from_instance_to_mulitenant_databases,
        name__ne='pdb$seed',
    )


# %%
def get_number_of_instances(related_lus_for_machines_with_products, required_license):
    """Get number of unique instances for different types of products."""
    path_from_lu_to_product = paths.LicensableUnit.to_product_via_abstract_machine
    path_from_product_to_product = paths.SoftwareProduct.to_product
    path_from_product_to_instance_via_software_component = paths.SoftwareProduct.to_db_instance_via_software_component
    path_from_product_to_instance_via_db_feature = paths.SoftwareProduct.to_db_instance_via_db_feature
    path_from_product_to_contained_db = paths.SoftwareProduct.to_contained_database
    path_from_product_to_instance_via_oem_feature = paths.SoftwareProduct.to_db_instance_via_oem_feature
    unique_instances = set()

    if isinstance(required_license, dict):
        publisher = required_license['product_info']['product_publisher']
        name = required_license['product_info']['product_name']
        edition = required_license['product_info']['product_edition']
    elif isinstance(required_license, licensing.RequiredLicense):
        publisher = required_license.publisher
        name = required_license.name
        edition = required_license.edition
    else:
        raise ValueError('get_number_of_instances is expecting a list consisting of either dicts or RequiredLicenses')

    for licensable_unit in related_lus_for_machines_with_products:
        related_products = db.get_related_iter(
            licensable_unit,
            path_from_lu_to_product,
            publisher=publisher,
            name=name,
            edition=edition,
            select_related=[
                path_from_product_to_product,
                path_from_product_to_instance_via_software_component,
                path_from_product_to_instance_via_db_feature,
                path_from_product_to_instance_via_oem_feature,
                path_from_product_to_contained_db,
            ],
        )
        for related_product in related_products:
            related_instances = related_product._related[path_from_product_to_instance_via_db_feature]
            related_multitenant_databases = related_product._related[path_from_product_to_contained_db]

            # Oracle Database Options
            if related_product.name in ORACLE_DB_OPTIONS:
                # Count contained databases in multitenant setup otherwise count instances
                unique_instances.update(related_multitenant_databases or related_instances)

            # Oracle Database Management Packs
            elif related_product.name in ORACLE_EM_PACKS:
                related_oem_instances = related_product._related[path_from_product_to_instance_via_oem_feature]
                # When instance is reached via the oem feature include all related multitenant databases.
                if related_oem_instances:
                    for related_instance in related_oem_instances:
                        related_multitenant_databases = get_multitenant_databases(related_instance)
                        unique_instances.update(related_multitenant_databases or [related_instance])

                # Otherwise only include the contained multitenant database which the oem feature is on or instance.
                else:
                    unique_instances.update(related_multitenant_databases or related_instances)

            # Oracle Database products
            elif related_product.name == 'database' and related_product.publisher == 'oracle':
                if related_product.edition == edition:
                    related_instances = related_product._related[path_from_product_to_instance_via_software_component]

                    for related_instance in related_instances:
                        related_multitenant_databases = get_multitenant_databases(related_instance)

                        # If multitenant databases exist do NOT count the DB instance since that will add an extra count
                        unique_instances.update(related_multitenant_databases or related_instances)

            # Sync with excluded mw products in the sdd
            elif related_product.name not in EXCLUDED_MIDDLEWARE_PRODUCTS:
                # All other middleware products just count the unique software products names
                related_software_products = related_product._related[path_from_product_to_product]
                unique_instances.update(product.name for product in related_software_products)

    return len(unique_instances)


# %%
def group_required_license_components(matching_component):
    """Group components based on metric and get the number of instances."""
    path_from_lu_to_product = paths.LicensableUnit.to_product_via_abstract_machine

    required_licenses = db.filter_iter(
        licensing.RequiredLicense,
        level=matching_component.level,
        publisher=matching_component.publisher,
        name=matching_component.name,
        edition=matching_component.edition,
        grouper=matching_component.grouper,
        quantifier=matching_component.quantifier,
    )

    components = []

    for required_license in required_licenses:
        component = {
            'quantity': required_license.quantity,
            'metric': required_license.chosen_metric,
        }

        # get the related licensable units for this component which are linked to a machine with relevant products
        related_lus_for_machines_with_products = db.filter_iter(
            licensing.LicensableUnit,
            **{f'{matching_component.chosen_metric}_grouper': matching_component.grouper},
            **{
                path_from_lu_to_product: {
                    'publisher': matching_component.publisher,
                    'name': matching_component.name,
                    'edition': matching_component.edition,
                },
            },
        )

        # the number of machines is equal to the number of relevant LUs as each LU is linked to a single machine
        component['Number of Machines'] = len(related_lus_for_machines_with_products)

        component['Number of Instances'] = get_number_of_instances(
            related_lus_for_machines_with_products,
            required_license,
        )

        components.append(component)

    # sort the required_license components by metric
    sorted_required_license_components = sorted(components, key=itemgetter('metric'))

    # group the sorted components by metric
    return {
        metric: list(group) for metric, group in groupby(sorted_required_license_components, key=itemgetter('metric'))
    }


# %%
def get_required_license_by_licensable_unit_type(required_licenses_by_product):
    lines = []
    header = [
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment="Name of the product category (group) per the software publisher's classification.",
        ),
        ReportField(
            'Product Sub-Category',
            comment="Name of the product sub-category per the software publisher's classification.",
        ),
        ReportField(
            'Product Name',
            comment="Name of the deployed product per the software publisher's classification.",
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Number of licenses consumed for this Licensable Unit Type.'),
        ReportField(
            'Licensable Unit Type',
            comment=(
                'A licensable unit is the smallest domain where a metric can be applied to calculate the license '
                'quantity. Since the same metric can be applied differently to different types of domains, the '
                'Licensable Unit Type is used to make the distinction.'
                '\n'
                '\nThis serves as an indication as to how publishers classify such domains.'
            ),
        ),
        ReportField(
            'Technology',
            comment='Technology type of Metric used.',
        ),
        ReportField(
            'Number of Machines',
            comment=(
                'Number of machines for this Licensable Unit Type where the product is deemed to be deployed. '
                "These can be physical or virtual, depending on what is hosting the product's components."
            ),
        ),
        ReportField(
            'Number of Instances',
            comment=(
                'Number of instances for this Licensable Unit Type where the product is deemed to be deployed.\n\n'
                'For Oracle Database products, each Oracle Database instance is counted.\n\n'
                'For multitenant databases, each pluggable database is counted separately.'
            ),
        ),
    ]

    # Group required licenses by product name, edition, and chosen_metric
    licenses_by_product_edition_metric = {}

    for (product_name, edition, _), grouped_required_licenses in required_licenses_by_product.items():
        allocated_metric = grouped_required_licenses['allocated_metric']
        required_license = grouped_required_licenses[allocated_metric]

        # Use NUP if PROC doesn't exist
        if not required_license and grouped_required_licenses[MetricCategory.NUP]:
            required_license = grouped_required_licenses[MetricCategory.NUP]

        if required_license is None:
            continue

        # Use product_name, edition, and chosen_metric as the key (instead of grouper)
        key = (product_name, edition, required_license.chosen_metric)

        if key not in licenses_by_product_edition_metric:
            licenses_by_product_edition_metric[key] = {
                'publisher': required_license.publisher,
                'quantifier': required_license.quantifier,
                'required_licenses': [],
            }

        licenses_by_product_edition_metric[key]['required_licenses'].append(required_license)

    # Generate report lines from the aggregated data
    for (product_name, edition, chosen_metric), grouped_data in licenses_by_product_edition_metric.items():
        publisher = grouped_data['publisher']
        quantifier = grouped_data['quantifier']
        required_licenses = grouped_data['required_licenses']

        # Calculate aggregated values once
        total_quantity = (
            sum(rl.quantity for rl in required_licenses if rl.quantity != math.inf)
            if all(rl.quantity != math.inf for rl in required_licenses)
            else 'error'
        )

        total_machines = sum(
            component['Number of Machines']
            for rl in required_licenses
            for components_group, components in group_required_license_components(rl).items()
            if chosen_metric == components_group
            for component in components
            if 'Number of Machines' in component
        )

        total_instances = sum(
            component['Number of Instances']
            for rl in required_licenses
            for components_group, components in group_required_license_components(rl).items()
            if chosen_metric == components_group
            for component in components
            if 'Number of Instances' in component
        )

        lines.append(
            {
                'data': [
                    ReportField('Publisher', value=publisher.title()),
                    ReportField(
                        'Product Category (Group)',
                        value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('category', ''),
                    ),
                    ReportField(
                        'Product Sub-Category',
                        value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('sub-category', ''),
                    ),
                    ReportField('Product Name', value=product_name.title() if product_name else None),
                    ReportField('Version', value='all'),
                    ReportField('Edition', value=edition.title() if edition else 'n/a'),
                    ReportField(
                        'Metric',
                        value=get_quantifier(quantifier).category.value,
                    ),
                ],
                'children': [
                    {
                        'data': [
                            ReportField('License Quantity', value=total_quantity),
                            ReportField('Licensable Unit Type', value=get_metric(chosen_metric).full_name),
                            ReportField('Technology', value=get_metric(chosen_metric).technology.value),
                            ReportField('Number of Machines', value=total_machines),
                            ReportField('Number of Instances', value=total_instances),
                        ],
                    },
                ],
            },
        )

    return {'data': lines, 'header': header}


# %%
def get_required_license_details(required_licenses_by_product):
    lines = []
    header = [
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Number of licenses consumed for this Licensable Unit.'),
        ReportField(
            'Licensable Unit',
            comment='A licensable unit is the smallest domain where a metric can be applied to calculate the license quantity.',
        ),
        ReportField(
            'Licensable Unit Type',
            comment=(
                'A licensable unit is the smallest domain where a metric can be applied to calculate the license '
                'quantity. Since the same metric can be applied differently to different types of domains, the '
                'Licensable Unit Type is used to make the distinction.'
                '\n'
                '\nThis serves as an indication as to how publishers classify such domains.'
            ),
        ),
        ReportField('Technology', comment='Technology type of Metric used.'),
    ]

    for (product_name, edition, _), grouped_required_licenses in required_licenses_by_product.items():
        allocated_metric = grouped_required_licenses['allocated_metric']
        required_license = grouped_required_licenses[allocated_metric]

        # Use NUP if PROC doesn't exist
        if not required_license and grouped_required_licenses[MetricCategory.NUP]:
            required_license = grouped_required_licenses[MetricCategory.NUP]

        lines.append(
            {
                'data': [
                    ReportField(
                        'Publisher',
                        value=required_license.publisher.title()
                        if getattr(required_license, 'publisher', None)
                        else None,
                    ),
                    ReportField(
                        'Product Category (Group)',
                        value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('category', ''),
                    ),
                    ReportField(
                        'Product Sub-Category',
                        value=PRODUCT_CATEGORIZATION.get(product_name, {}).get('sub-category', ''),
                    ),
                    ReportField('Product Name', value=product_name.title() if product_name else None),
                    ReportField('Version', value='all'),
                    ReportField('Edition', value=edition.title() if edition else 'n/a'),
                    ReportField(
                        'Metric',
                        value=allocated_metric.value,
                    ),
                ],
                'children': [
                    {
                        'data': [
                            ReportField(
                                'License Quantity',
                                value=required_license.quantity if required_license.quantity != math.inf else 'error',
                            ),
                            ReportField(
                                'Licensable Unit Type',
                                value=get_metric(required_license.chosen_metric).full_name,
                            ),
                            ReportField(
                                'Licensable Unit',
                                value=get_licensable_unit_identifier(
                                    required_license.chosen_metric,
                                    required_license.grouper,
                                ),
                            ),
                            ReportField(
                                'Technology',
                                value=get_metric(required_license.chosen_metric).technology.value,
                            ),
                        ],
                    },
                ],
            },
        )

    descriptions = [
        'This overview shows the quantity of licenses required, categorized by Licensable Unit.',
        'It depicts where the licenses are deployed within the infrastructure. For further details, refer to the Licensable Unit column.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def get_required_license_violations():
    lines = [
        *violations.get_oracle_databases_standard_edition_violations(),
        *violations.get_oracle_databases_standard_edition_vmware_violations(),
        *violations.get_oracle_databases_standard_edition_2_thread_violations(),
        *violations.get_rac_violations(),
        *violations.get_features_on_standard_edition_violations(),
    ]

    header = [
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField(
            'Restriction Comments',
            comment='Summary of the potential breaches resulted from product deployments that do not adhere to the software Publisher’s licensing rules.',
        ),
    ]

    descriptions = [
        'This overview shows the potential breaches resulted from product deployments that do not adhere',
        'to the software Publisher’s licensing rules.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def generate_report():
    required_licenses_by_product = group_by_product()
    with ExcelReport('7_required_licenses.xlsx', use_cell_variants=False) as report:
        report.add_styled_data_sheet(
            **get_required_license_summary(required_licenses_by_product),
            name='Required Licenses Summary',
        )
        report.add_styled_nested_data_sheet(
            **get_required_license_by_licensable_unit_type(required_licenses_by_product),
            name='Required Licenses by LU Type',
            descriptions=[
                'This report shows consumed license quantities broken down by Licensable Unit Type.',
                'This indicates where in the infrastructure the licenses are deployed - see more explanations on the Licensable Unit Type column.',
            ],
            export_parquet=True,
        )
        report.add_styled_nested_data_sheet(
            **get_required_license_details(required_licenses_by_product),
            name='Required Licenses Details',
            export_parquet=True,
        )
        report.add_styled_data_sheet(
            **get_required_license_violations(),
            name='Required Licenses Breaches',
        )


# %%
def run(*args):
    generate_report()

    return {'file~7_required_licenses.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
