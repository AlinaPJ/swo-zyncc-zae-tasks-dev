# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from augmentation import utils

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['machines_not_classified']


# %%
def get_machines_not_classified_attributes():
    return sorted(
        {
            tuple(utils.get_machine_attributes(machine))
            for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine)
            if utils.machine_classifier(machine) == 'unclassified'
        },
    )


# %%
def run(*args):
    machines_not_classified_attributes = get_machines_not_classified_attributes()
    failure_count = len(machines_not_classified_attributes)
    if failure_count:
        report_result(
            count=failure_count,
            status=Impact.ERROR,
            message=(
                f'{failure_count} unmatched machine classification profiles in '
                'augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION'
            ),
        )

    return {
        'machines_not_classified': [
            str(machine_not_classified_attributes)
            for machine_not_classified_attributes in machines_not_classified_attributes
        ],
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
