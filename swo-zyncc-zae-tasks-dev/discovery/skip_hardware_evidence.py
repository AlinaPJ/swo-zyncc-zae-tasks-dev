# %% [markdown]
# # Check if hardware infrastructure report was provided.
#
# Mark hardware relevant evidence files as loaded to skip them during raw data loading stage.


# %%
from zae_data_models import files

from taskrunner.graphdb import db
from taskrunner.util import Impact, report_result

from shared import raw_paths

# %%
INPUT = ['duplicate_sets']
OUTPUT = ['skipped_evidence_files', 'evidence_sets_to_load']

# %%
EVIDENCE_SET_TYPES_TO_SKIP = (
    'cpu_queries',
    'oracle_linux_kvm_output',
    'power_cli',
    'rv_tools',
    't_systems_report',
)

# %%
EVIDENCE_FILE_TYPES_TO_SKIP = (
    ('fnms_reports', 'all_inventory'),
    ('fnms_reports', 'cloud_service_provider'),
    ('fnms_reports', 'virtual_devices_and_clusters'),
    ('sccm', 'v_r_system'),
    ('snow', 'all_computers'),
    ('snow', 'all_virtual_servers'),
    ('snow', 'servers_per_datacenter'),
)


# %%
def is_hardware_infrastructure_report_provided():
    """Check if hardware infrastructure file exists in the provided evidence set."""
    return bool(
        db.filter(
            files.EvidenceFile,
            identified_evidence_set_type='provided',
            identified_type='hardware_infrastructure',
        ),
    )


# %%
def mark_skipped_files_as_loaded():
    """Mark all files in the evidence sets to skip as loaded and the same for a specific set of evidence files."""
    evidence_files_to_skip = db.filter(files.EvidenceFile, identified_evidence_set_type__in=EVIDENCE_SET_TYPES_TO_SKIP)
    for evidence_set_type, evidence_file_type in EVIDENCE_FILE_TYPES_TO_SKIP:
        evidence_files_to_skip.extend(
            db.filter(
                files.EvidenceFile,
                identified_evidence_set_type=evidence_set_type,
                identified_type=evidence_file_type,
            ),
        )

    for evidence_file in evidence_files_to_skip:
        evidence_file._loaded = True

    db.bulk_update(evidence_files_to_skip)

    return evidence_files_to_skip


# %%
def get_evidence_sets_to_load():
    path_to_evidence_file_loaded = raw_paths.EvidenceSet.to_evidence_file_loaded
    return db.filter(
        files.EvidenceSet,
        **{path_to_evidence_file_loaded: False},
    )


# %%
def run(*args):
    if is_hardware_infrastructure_report_provided():
        skipped_evidence_files = mark_skipped_files_as_loaded()

        report_result(
            count=len(skipped_evidence_files),
            status=Impact.WARNING,
            message=f'Hardware infrastructure report provided, {len(skipped_evidence_files)} evidence file(s) skipped.',
        )

        return {
            'skipped_evidence_files': skipped_evidence_files,
            'evidence_sets_to_load': get_evidence_sets_to_load(),
        }

    report_result(count=0, message='Hardware infrastructure report not provided so no evidence files skipped.')

    return {
        'skipped_evidence_files': [],
        'evidence_sets_to_load': get_evidence_sets_to_load(),
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
