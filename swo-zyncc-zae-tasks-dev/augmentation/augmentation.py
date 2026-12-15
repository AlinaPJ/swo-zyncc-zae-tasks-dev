# %% [markdown]
# # Interrupt processing for augmentation
#
# Check if the user is finished with augmentation, if the user has
# not finished, direct them to the augmentation interface. Otherwise
# continue processing

# %%
import json

from zae_data_models import infrastructure, products, tangible

from taskrunner.consts import settings

from augmentation import transformers
from shared import consolidated_paths as paths

# %%
INPUT = ['unidentified_hardware', 'processed_sparc_machines', 'processed_aix_machines']
OUTPUT = ['saved_augmentations']


# %%
PATHS = {
    products.SoftwareProduct: [
        paths.SoftwareProduct.to_abstract_machine_via_software_component,
    ],
    infrastructure.ConsolidatedDbInstance: [
        paths.ConsolidatedDbInstance.to_abstract_machine,
    ],
    infrastructure.ConsolidatedSoftwareComponent: [
        paths.ConsolidatedSoftwareComponent.to_abstract_machine,
    ],
    infrastructure.ConsolidatedVirtualConfiguration: [
        paths.ConsolidatedVirtualConfiguration.to_abstract_machine,
        paths.ConsolidatedVirtualConfiguration.to_abstract_machine_via_software_component,
    ],
    tangible.ConsolidatedCpu: [
        paths.ConsolidatedCpu.to_physical_machine,
    ],
    tangible.ConsolidatedPhysicalMachine: [],
}


# %%
def run(*args):
    all_augmented = transformers.get_all_augmented(PATHS)

    file_path = settings.decision_path / 'augmentations.json'

    # Backup previous augmentations
    if file_path.is_file():
        file_path.rename(file_path.parent / 'augmentations_previous.json')

    with file_path.open('w') as file:
        json.dump(all_augmented, file, indent=4)

    return {
        'saved_augmentations': all_augmented,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
