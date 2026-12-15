# %% [markdown]
# # Technical Analysis Preparation Outcome
#
# This task creates a summary report describing the outcome of TA Preparation.

# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from identification.reports.software_deployment_details import SddReport
from licensing.metrics import HardwareClass
from shared import consolidated_paths as paths

# %%
INPUT = ['licensing_done']
OUTPUT = ['ta_preparation_outcome']

# %%
path_to_software_product = paths.ConsolidatedAbstractMachineReports.to_software_products_via_belongs_to
path_to_licensable_unit = paths.ConsolidatedAbstractMachineReports.to_licensable_units_via_belongs_to
path_from_parent_data_to_evidence_file = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA


# %%
def has_product_of_type(abstract_machine, product_group):
    """Use the software classification method from the SDD.

    Expected return value of the SDD classification method is a ReportGroup
    object with multiple ReportFields. This needs to be unpacked.

    The return value of this function is True if the abstract machine has software products
    and any of those products is of product_group type. Otherwise it returns False.

    """
    sdd = SddReport(sheet_type='Complete', report='infrastructure_overview')
    software_components_counts = sdd.get_software_component_counts(abstract_machine)
    if not software_components_counts:
        return False

    return any(product_group == field.header for field in software_components_counts[0].fields)


# %%
def get_evidence_set_types_for_machines(abstract_machines):
    evidence_types_for_all_abstract_machines = set()

    for machine in abstract_machines:
        for evidence_file in machine._related[path_from_parent_data_to_evidence_file]:
            evidence_types_for_all_abstract_machines.add(evidence_file.identified_evidence_set_type)

    return evidence_types_for_all_abstract_machines


# %%
def get_machines_with_products(abstract_machines, product_group=None):
    if product_group:
        return [
            machine
            for machine in abstract_machines
            if (machine._related[path_to_software_product] and has_product_of_type(machine, product_group))
        ]
    return [machine for machine in abstract_machines if machine._related[path_to_software_product]]


# %%
def report_per_machine_set(abstract_machines):
    return {
        'evidence types': get_evidence_set_types_for_machines(abstract_machines),
        'count': len(abstract_machines),
        '# with any relevant software product': len(get_machines_with_products(abstract_machines)),
        '# with oracle db products': len(get_machines_with_products(abstract_machines, 'Database')),
        '# with oracle mw products': len(get_machines_with_products(abstract_machines, 'Middleware')),
        '# with java products': len(get_machines_with_products(abstract_machines, 'Java')),
    }


# %%
def machine_is_classified_as(machine, hardware_class):
    """Use the calculated licensable units to determine the hardware technology.

    This method is not optimal for the classification, but its advantage is that
    it reuses licensable unit logic. The main issue is that a single machine can
    get multiple licensable unit calculations and as such, a machine could be
    classified in multiple different classes.

    """
    for licensable_unit in machine._related[path_to_licensable_unit]:
        return any(hardware_class in key for key, _ in licensable_unit)


# %%
def filter_machines(machines, hardware_class):
    return [machine for machine in machines if machine_is_classified_as(machine, hardware_class)]


# %%
def run(licensing_done):
    all_abstract_machines = db.all(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[
            path_to_software_product,
            path_to_licensable_unit,
            path_from_parent_data_to_evidence_file,
        ],
    )

    report = {
        'all abstract machines': report_per_machine_set(all_abstract_machines),
        'standalone physical machines': report_per_machine_set(
            filter_machines(all_abstract_machines, HardwareClass.PHYSICAL_MACHINE.value),
        ),
        'cloud machines': report_per_machine_set(filter_machines(all_abstract_machines, HardwareClass.CLOUD.value)),
        'vmware': report_per_machine_set(filter_machines(all_abstract_machines, HardwareClass.VMWARE.value)),
        'ovm x86': report_per_machine_set(filter_machines(all_abstract_machines, HardwareClass.OVM_X86.value)),
        'ovm sparc': report_per_machine_set(filter_machines(all_abstract_machines, HardwareClass.OVM_SPARC.value)),
        'oracle solaris zones': report_per_machine_set(
            filter_machines(all_abstract_machines, HardwareClass.SOLARIS.value),
        ),
        'ibm lpar': report_per_machine_set(filter_machines(all_abstract_machines, HardwareClass.IBM_LPAR.value)),
        'floating abstract machines': report_per_machine_set(
            filter_machines(all_abstract_machines, HardwareClass.FLOATING_MACHINE.value),
        ),
    }

    count_all_machines = report['all abstract machines']['count']
    count_machines_any_products = report['all abstract machines']['# with any relevant software product']
    count_floating_machine_any_product = report['floating abstract machines']['# with any relevant software product']

    reasons_to_disqualify = []

    if count_machines_any_products and count_floating_machine_any_product / count_machines_any_products > 0.5:
        reasons_to_disqualify.append('More than half of the machines with relevant products are unidentified.')

    if (
        report['vmware']['# with any relevant software product']
        and 'power_cli' not in report['vmware']['evidence types']
        and 'rv_tools' not in report['vmware']['evidence types']
    ):
        reasons_to_disqualify.append('There are products on VMware infrastructure without accurate data.')

    all_reasons_to_disqualify = ' '.join(reasons_to_disqualify)

    if count_machines_any_products <= 100:
        report_result(
            count=count_machines_any_products,
            status=Impact.SUCCESS,
            message=f'Good NWoW candidate. There are {count_machines_any_products} machines with relevant products out of a total of {count_all_machines} machines!',
        )
    elif count_machines_any_products > 2000 or reasons_to_disqualify:
        report_result(
            count=count_machines_any_products,
            status=Impact.ERROR,
            message=f'Not a NWoW candidate. There are {count_machines_any_products} machines with relevant products out of a total of {count_all_machines} machines! {all_reasons_to_disqualify}',
        )
    else:
        report_result(
            count=count_machines_any_products,
            status=Impact.WARNING,
            message=f'It is uncertain if this is a NWoW candidate. There are {count_machines_any_products} machines with relevant products out of a total of {count_all_machines} machines! Check the rest of the details!',
        )

    return {'ta_preparation_outcome': report}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
