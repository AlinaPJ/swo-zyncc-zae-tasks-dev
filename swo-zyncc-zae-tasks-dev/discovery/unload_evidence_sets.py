# %% [markdown]
# # Unload evidence sets
#
# Finds all evidence sets marked as _to_be_removed and unloads their related files.

# %%

from itertools import groupby
from operator import attrgetter

from zae_data_models import files

from taskrunner.graphdb import db
from taskrunner.util import report_result

from shared import raw_paths

# %%
INPUT = ['discovery_cleared']
OUTPUT = ['unloaded_evidence_sets']


# %%
def unload_evidence_sets():
    """Unload (remove) existing evidence sets that have been marked as "_to_be_removed" by the handler.

    Evidence sets are marked via "Remove loaded evidence" through tools
    Evidence sets, evidence files, raw data records, and their relations are removed

    """
    path_to_files = raw_paths.EvidenceSet.to_evidence_files
    path_to_raw = raw_paths.EvidenceSet.to_raw_data

    evidence_sets = db.filter(
        files.EvidenceSet,
        _to_be_removed=True,
        select_related=[path_to_files, path_to_raw],
    )

    raw_data_records = sorted(
        [raw_data for evidence_set in evidence_sets for raw_data in evidence_set._related[path_to_raw]],
        key=attrgetter('__table__'),
    )

    raw_data_records_by_model = groupby(raw_data_records, attrgetter('__table__'))

    # Bulk delete raw data records by their model
    for _, grouped_raw_data_records in raw_data_records_by_model:
        db.bulk_delete([raw_data_record._id for raw_data_record in grouped_raw_data_records])

    evidence_files = [
        evidence_file for evidence_set in evidence_sets for evidence_file in evidence_set._related[path_to_files]
    ]

    db.bulk_delete([evidence_file._id for evidence_file in evidence_files])
    db.bulk_delete([evidence_set._id for evidence_set in evidence_sets])
    db.clear_abandoned_relations()

    return len(evidence_sets), (
        f'{len(evidence_sets)} evidence set(s), '
        f'{len(evidence_files)} evidence file(s), '
        f'and {len(raw_data_records)} raw data object(s) were removed.'
    )


# %%
def run(*args):
    evidence_sets_count, output_message = unload_evidence_sets()

    report_result(count=evidence_sets_count, message=output_message)

    return {
        'unloaded_evidence_sets': output_message,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
