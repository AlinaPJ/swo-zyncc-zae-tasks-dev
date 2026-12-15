# %% [markdown]
# # Automatic augmentation
#
# This task corrects data for SPARC machines with data from a lookup table.

# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from inventory.physical_machines import AIX_HARDWARE, SPARC_HARDWARE
from shared import consolidated_paths as paths

# %%
INPUT = ['applied_augmentations']
OUTPUT = ['processed_sparc_machines', 'processed_aix_machines']


# %%
path_to_software_component = paths.ConsolidatedAbstractMachine.to_software_component
path_to_ldom_configuration = paths.ConsolidatedAbstractMachine.to_ldom_config
path_manages_ldom_configuration = paths.ConsolidatedSoftwareComponent.to_managed_ldom_configuration
path_to_zone_configuration = paths.ConsolidatedAbstractMachine.to_zone_config
path_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine
path_to_cpu = paths.ConsolidatedPhysicalMachine.to_cpu


# %%
def get_sparc_machines():
    ldom_zone_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldom_configuration: {'name': 'primary'},
        },
    )
    managed_ldom_zone_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_software_component: {
                'name': 'ldom manager',
                path_manages_ldom_configuration: True,
            },
        },
    )
    non_ldom_zone_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldom_configuration: False,
            path_to_zone_configuration: {'zone_name': 'global'},
        },
    )

    return {*ldom_zone_machines, *managed_ldom_zone_machines, *non_ldom_zone_machines}


# %%
def get_aix_machines():
    aix_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_software_component: {
                'type': infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
                'name': 'aix',
            },
        },
    )

    return {*aix_machines}


# %%
def augment_machine(machine, unaugmented_machines, unknown_lookup_values, hw_type=None):
    physical_machines = db.get_related(machine, path_to_physical_machine, select_related=[path_to_cpu])

    if len(physical_machines) != 1:
        unaugmented_machines.add(machine)
        return None

    physical_machine = physical_machines[0]
    # Some upstream loaders (e.g. provided hardware_infrastructure LPAR rows) create a
    # PhysicalMachine without an attached Cpu. In that case the CPU-derived parts of the lookup
    # tuple are pinned to None so the machine is still recorded as an unknown lookup value
    # (surfacing it to the analyst) rather than being silently counted as augmented. The CPU
    # attribute overwrite at the end is then bypassed because there is no Cpu to update.
    related_cpus = physical_machine._related[path_to_cpu]
    cpu = related_cpus[0] if related_cpus else None

    if hw_type == 'SPARC':
        lookup_values = (
            physical_machine.family,
            physical_machine.model,
            cpu.family if cpu else None,
            cpu.model if cpu else None,
            cpu.speed if cpu else None,
        )

        new_values = SPARC_HARDWARE.get(lookup_values)
    elif hw_type == 'AIX':
        if cpu and cpu._original:
            lookup_values = (
                physical_machine.family,
                physical_machine.model,
                cpu.family,
                # Key may be absent from the snapshot if the field was unset when captured.
                cpu._original.get('number_of_cores'),
                cpu.speed,
            )
            if SPARC_HARDWARE.get(lookup_values):
                # In this scenario the object already is augmented
                unaugmented_machines.add(machine)
                return None
        else:
            lookup_values = (
                physical_machine.family,
                physical_machine.model,
                cpu.family if cpu else None,
                cpu.number_of_cores if cpu else None,
                cpu.speed if cpu else None,
            )

        new_values = AIX_HARDWARE.get(lookup_values)
    else:
        raise NotImplementedError

    if not new_values:
        unaugmented_machines.add(machine)
        unknown_lookup_values.add(lookup_values)
        return None

    physical_machine.number_of_cpus = new_values['processors']
    db.update(physical_machine._id, physical_machine.dict())

    # Only overwrite CPU attributes when a Cpu is actually attached to the physical machine.
    if cpu:
        cpu.number_of_cores = new_values['cores_per_processor']
        cpu.threads_per_core = new_values['threads_per_core']
        db.update(cpu._id, cpu.dict())


# %%
def run(*args):
    sparc_machines = get_sparc_machines()
    aix_machines = get_aix_machines()

    unaugmented_machines_sparc = set()
    unknown_lookup_values_sparc = set()

    unaugmented_machines_aix = set()
    unknown_lookup_values_aix = set()

    for sparc_machine in sparc_machines:
        augment_machine(sparc_machine, unaugmented_machines_sparc, unknown_lookup_values_sparc, hw_type='SPARC')

    for aix_machine in aix_machines:
        augment_machine(aix_machine, unaugmented_machines_aix, unknown_lookup_values_aix, hw_type='AIX')

    if unknown_lookup_values_sparc:
        report_result(
            count=len(unaugmented_machines_sparc),
            status=Impact.WARNING,
            message=f'{len(unaugmented_machines_sparc)} sparc machines not augmented.',
        )
    else:
        report_result(
            count=len(sparc_machines),
            status=Impact.SUCCESS,
            message=f'{len(sparc_machines)} sparc machines successfully augmented.',
        )

    if unknown_lookup_values_aix:
        report_result(
            count=len(unaugmented_machines_aix),
            status=Impact.WARNING,
            message=f'{len(unaugmented_machines_aix)} AIX machines not augmented.',
        )
    else:
        report_result(
            count=len(aix_machines),
            status=Impact.SUCCESS,
            message=f'{len(aix_machines)} AIX machines successfully augmented.',
        )

    return {
        'processed_sparc_machines': {
            'augmented': sparc_machines - unaugmented_machines_sparc,
            'not_augmented': unaugmented_machines_sparc,
            'unknown_lookup_values': unknown_lookup_values_sparc,
        },
        'processed_aix_machines': {
            'augmented': aix_machines - unaugmented_machines_aix,
            'not_augmented': unaugmented_machines_aix,
            'unknown_lookup_values': unknown_lookup_values_aix,
        },
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
