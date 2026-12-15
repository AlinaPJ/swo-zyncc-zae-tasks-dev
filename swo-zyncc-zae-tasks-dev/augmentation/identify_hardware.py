# %% [markdown]
# # Create hardware models in database and link to models they identify
#
# This task creates entries in the database for all CPUs and Physical machines
# in the inventory. Then tries to match ConsolidatedCpus and ConsolidatedPhysicalMachines
# to those hardware models.

# %%
from first import first
from zae_data_models import hardware_models, relations, tangible

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from inventory import cpus, physical_machines

# %%
INPUT = ['applied_augmentations']
OUTPUT = ['unidentified_hardware']


# %%
def get_name(model):
    return (
        f'{model.manufacturer or "unknown"}_{model.family or "unknown"}_{model.model or "unknown"}'.replace(' ', '_')
        .replace('-', '_')
        .upper()
    )


# %%
def create_cpus():
    hardware_cpus = {cpu.name: hardware_models.CpuModel(**cpu.value) for cpu in cpus.CpuRepo}
    with db.create_batch() as batch_db:
        for hardware_cpu in hardware_cpus.values():
            batch_db.save(hardware_cpu)


# %%
def create_physical_machines():
    hardware_physical_machines = {
        physical_machine.name: hardware_models.PhysicalMachineModel(**physical_machine.value)
        for physical_machine in physical_machines.PhysicalMachineRepo
    }
    with db.create_batch() as batch_db:
        for hardware_physical_machine in hardware_physical_machines.values():
            batch_db.save(hardware_physical_machine)

    return hardware_physical_machines


# %%
def identify_hardware():
    create_cpus()
    hardware_physical_machines = create_physical_machines()

    with db.create_batch() as batch_db:
        unidentified_cpus = set()
        for cpu in db.all_iter(tangible.ConsolidatedCpu):
            # Conditionally filter on family if defined
            filter_conditions = {
                'model': cpu.model,
                'manufacturer': cpu.manufacturer,
            }
            if getattr(cpu, 'family', None):
                filter_conditions['family'] = cpu.family
            hardware_cpu = first(db.filter(hardware_models.CpuModel, **filter_conditions))
            if not hardware_cpu:
                unidentified_cpus.add(get_name(cpu))
            else:
                batch_db.save_relation(hardware_cpu, relations.Identifies(), cpu)

        unidentified_physical_machines = set()
        for physical_machine in db.all_iter(tangible.ConsolidatedPhysicalMachine):
            try:
                hardware_physical_machine = hardware_physical_machines[get_name(physical_machine)]
            except KeyError:
                unidentified_physical_machines.add(get_name(physical_machine))
            else:
                batch_db.save_relation(hardware_physical_machine, relations.Identifies(), physical_machine)

    return {
        'cpu': unidentified_cpus,
        'physical_machine': unidentified_physical_machines,
    }


# %%
def run(*args):
    unidentified_hardware = identify_hardware()

    failure_count = sum(len(values) for values in unidentified_hardware.values())
    if failure_count:
        report_result(
            count=failure_count,
            status=Impact.WARNING,
            message=f'Unable to identify {failure_count} CPUs and/or physical machines',
        )

    return {
        'unidentified_hardware': unidentified_hardware,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
