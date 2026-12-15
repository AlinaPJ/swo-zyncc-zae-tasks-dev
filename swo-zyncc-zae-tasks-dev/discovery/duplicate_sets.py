# %% [markdown]
# # Find duplicate evidence sets
#
# Report on (likely) duplicate evidence sets and
# where they were found

# %%
from itertools import groupby
from operator import attrgetter
from pathlib import Path

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import raw_paths

# %%
INPUT = ['evidence_sets']
OUTPUT = ['duplicate_sets']


# %%
def identify_duplicate_evidence_sets(evidence_sets):
    """For the given evidence sets determine which are duplicates and if any can be picked over the others.

    Return a list of duplicate groups and a list of chosen evidence sets from each group,
    also include an Impact to indicate the severity. Impact will be SUCCESS if there are no duplicated,
    WARNING if single evidence sets could be chosen for each group, and ERROR if not one could be chosen
    for a group.

    """
    keyfunc = attrgetter('type', 'collection_id', 'name')

    duplicate_evidence_set_groups = []
    for _, duplicate_evidence_set_group in groupby(sorted(evidence_sets, key=keyfunc), key=keyfunc):
        duplicate_evidence_set_group = set(duplicate_evidence_set_group)

        if len(duplicate_evidence_set_group) > 1:
            duplicate_evidence_set_groups.append(duplicate_evidence_set_group)

    impact_status = Impact.SUCCESS
    chosen_evidence_sets = []
    path_to_evidence_files = raw_paths.EvidenceSet.to_evidence_files

    for duplicate_group in duplicate_evidence_set_groups:
        chosen_evidence_set, duplicate_error = pick_evidence_set(duplicate_group)

        if chosen_evidence_set:
            chosen_evidence_sets.append(chosen_evidence_set)

            updated_evidence_files = []

            for evidence_set in duplicate_group:
                if evidence_set is chosen_evidence_set:
                    continue

                evidence_files = db.get_related(evidence_set, path_to_evidence_files)

                # Mark each evidence file as already "loaded" so they are ignored when
                # actually loading the evidence files
                for evidence_file in evidence_files:
                    evidence_file._loaded = True
                    updated_evidence_files.append(evidence_file)

            db.bulk_update(updated_evidence_files)

        else:
            # None could be chosen, so choose all
            chosen_evidence_sets.extend(duplicate_group)

        if duplicate_error == Impact.ERROR and all(
            evidence_set.type == 'zyncc_workflow' for evidence_set in duplicate_group
        ):
            # Zyncc Workflow metadata files recur by design across archives/resubmissions; all
            # copies are still kept and loaded, without any impact on the task's reported status.
            duplicate_error = Impact.SUCCESS

        impact_status = max(duplicate_error, impact_status)

    return duplicate_evidence_set_groups, chosen_evidence_sets, impact_status


def pick_evidence_set(evidence_sets):
    """Take a list of (duplicate) evidence sets and determine which evidence set would be ideal to use.

    - If the evidence sets can be sorted by date, choose the newest one and mark this case with Impact.WARNING.
    - If the evidence sets are identical and cannot be sorted by date, sort them by path and choose the
      first and mark this case with Impact.WARNING.
    - If no decision can be made don't pick one, all should be loaded, and mark this with Impact.ERROR.

    """
    if valid_dates(evidence_sets):
        # FIXME: Actually parse the received_date as a date
        keyfunc = attrgetter('received_date')
        newest_evidence_sets = list(
            next(
                groupby(
                    sorted(evidence_sets, key=keyfunc, reverse=True),
                    key=keyfunc,
                ),
            )[1],
        )

        if len(newest_evidence_sets) == 1:
            return newest_evidence_sets[0], Impact.WARNING

    if has_identical_files(evidence_sets):
        evidence_set = min(evidence_sets, key=attrgetter('path'))
        return evidence_set, Impact.WARNING

    return None, Impact.ERROR


def valid_dates(evidence_sets):
    """Check if all evidence sets have a valid date."""
    return all(
        evidence_set.received_date
        and not evidence_set.received_date.isspace()
        and evidence_set.received_date != 'Unknown'
        for evidence_set in evidence_sets
    )


def has_identical_files(evidence_sets):
    """Consider evidence files in evidence sets to determines if they are identical or not.

    To be considered identical each evidence set must have an identical number of evidence files alongside
    each evidence file having matching names and file sizes

    """
    evidence_sets = list(evidence_sets)
    path_to_evidence_files = raw_paths.EvidenceSet.to_evidence_files
    keyfunc = attrgetter('name')

    reference_set_evidence_files = db.get_related(evidence_sets[0], path_to_evidence_files)
    sorted_reference_set_evidence_files = sorted(reference_set_evidence_files, key=keyfunc)

    for evidence_set in evidence_sets[1:]:
        evidence_files = db.get_related(evidence_set, path_to_evidence_files)

        if len(evidence_files) != len(reference_set_evidence_files):
            return False

        sorted_evidence_files = sorted(evidence_files, key=keyfunc)

        for evidence_file, first_set_evidence_file in zip(
            sorted_evidence_files,
            sorted_reference_set_evidence_files,
            strict=True,
        ):
            if (
                evidence_file.name != first_set_evidence_file.name
                or Path.stat(evidence_file.path).st_size != Path.stat(first_set_evidence_file.path).st_size
            ):
                return False

    return True


# %%
def run(evidence_sets):
    results, _, impact_status = identify_duplicate_evidence_sets(evidence_sets)

    failure_count = len(results)
    report_result(
        count=failure_count,
        status=impact_status,
        message=f'{failure_count} evidence set(s) found multiple times',
    )

    return {
        'duplicate_sets': results,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
