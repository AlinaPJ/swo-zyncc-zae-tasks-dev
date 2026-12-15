# %% [markdown]
# # Identification coverage checks
#
# Check if there are components for which no covering SoftwareProduct is created.

# %%
from collections import defaultdict

from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = [
    'uncovered_components',
    'uncovered_transactions',
    'uncovered_responsibilities',
]


# %%
def check_uncovered_non_operating_system_software_components():
    """Give all unique names of (non-OS) SoftwareComponents not covered by a SoftwareProduct."""
    uncovered_components = db.filter_iter(
        infrastructure.ConsolidatedSoftwareComponent,
        name__ne=None,
        type__ne=SoftwareComponentType.OPERATING_SYSTEM,
        **{
            paths.TO_COVERING_SOFTWARE_PRODUCT: False,
        },
    )

    unique_results = defaultdict(set)

    for component in uncovered_components:
        unique_results[component.name or ''].add(
            tuple(component.dict(include={'publisher', 'version', 'edition', 'type'}).items()),
        )

    results = {name: [dict(details) for details in extra] for name, extra in unique_results.items()}

    return results


# %%
def check_uncovered_sap_transactions():
    """Give all unique names of SapTransactions not covered by a SoftwareProduct."""
    uncovered_transactions = db.filter_iter(
        infrastructure.ConsolidatedSapTransaction,
        name__ne=None,
        **{
            paths.TO_COVERING_SOFTWARE_PRODUCT: False,
        },
    )

    results = sorted({transaction.name for transaction in uncovered_transactions})

    return results


# %%
def check_uncovered_ebs_responsibilities():
    """Give all unique names of EbsResponsibility not covered by a SoftwareProduct."""
    uncovered_responsibilities = db.filter_iter(
        infrastructure.ConsolidatedEbsResponsibility,
        name__ne=None,
        **{
            paths.TO_COVERING_SOFTWARE_PRODUCT: False,
        },
    )

    results = sorted({responsibility.name for responsibility in uncovered_responsibilities})

    return results


# %%
def run(*args):
    uncovered_components = check_uncovered_non_operating_system_software_components()
    uncovered_transactions = check_uncovered_sap_transactions()
    uncovered_responsibilities = check_uncovered_ebs_responsibilities()

    failure_count = len(uncovered_components) + len(uncovered_transactions) + len(uncovered_responsibilities)
    if failure_count:
        report_result(
            count=failure_count,
            status=Impact.ERROR,
            message=(
                f'{failure_count} types of uncovered non-operating system SoftwareComponents and/or '
                'SapTransactions and/or EbsResponsibilities found'
            ),
        )

    return {
        'uncovered_components': uncovered_components,
        'uncovered_transactions': uncovered_transactions,
        'uncovered_responsibilities': uncovered_responsibilities,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
