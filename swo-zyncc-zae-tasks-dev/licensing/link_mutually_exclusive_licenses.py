import logging

from zae_data_models import licensing, relations

from taskrunner.graphdb import db

from licensing.metrics import MetricCategory
from licensing.quantifiers import get_quantifier
from licensing.reports.required_licenses import get_licensable_unit_identifier

logger = logging.getLogger('zae')


INPUT = ['quantifications']
OUTPUT = ['exclusions_created']


def link_mutually_exclusive_licenses() -> int:
    """Link mutually exclusive licenses based on their quantifiers.

    This function identifies pairs of licenses that are mutually exclusive
    based on their quantifiers (NUP and PROC) and creates Excludes relationships
    between them. It groups licenses by their essential product identifiers
    (name, publisher, edition, grouper, level) and checks if both NUP and PROC licenses
    exist for the same product combination.

    Returns:
        Number of Excludes relationships created.
    """
    logger.info('Linking mutually exclusive licenses...')
    # Get all required licenses
    required_licenses = db.all_iter(licensing.RequiredLicense)

    # Group by product details
    licenses_by_key = {}

    for rl in required_licenses:
        # Skip licenses with no quantity
        if not rl.quantity:
            continue

        licensable_unit = get_licensable_unit_identifier(rl.chosen_metric, rl.grouper)

        # Create a unique key using the essential product identifiers
        key = (
            rl.name,  # Product name
            rl.publisher,  # Publisher
            rl.edition,  # Edition
            licensable_unit,  # Licensable unit identifier
            rl.level,  # Level
        )

        # Get the metric category (NUP or PROC)
        try:
            category = get_quantifier(rl.quantifier).category
        except Exception as e:
            logger.warning(f'Could not determine category for {rl.name} with quantifier {rl.quantifier}: {e}')
            continue

        if key not in licenses_by_key:
            licenses_by_key[key] = {}

        # Store in the appropriate category slot
        licenses_by_key[key][category] = rl

    # Now create exclusion relationships between NUP and PROC licenses
    count = 0
    with db.create_batch() as batch_db:
        for licenses_by_category in licenses_by_key.values():
            # If both NUP and PROC exist for this product combination
            if MetricCategory.NUP in licenses_by_category and MetricCategory.PROC in licenses_by_category:
                nup_license = licenses_by_category[MetricCategory.NUP]
                proc_license = licenses_by_category[MetricCategory.PROC]

                # Create bidirectional exclusion relationship
                batch_db.save_relation(nup_license, relations.Excludes(), proc_license)
                batch_db.save_relation(proc_license, relations.Excludes(), nup_license)
                count += 2  # Count both directions

    return count


def run(*args):
    exclusions_count = link_mutually_exclusive_licenses()

    return {'exclusions_created': exclusions_count}


if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
