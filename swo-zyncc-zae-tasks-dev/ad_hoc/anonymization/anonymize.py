# %% [markdown]
# # Anonymize files
#
# This script processes and anonymizes all files discovered
# during the discovery process according to the anonymization
# catalog in `ad_hoc/anonymization/catalog.py`
#
# This script requires raw data loading to have finished.

# %%
import json

from pathlib import Path

from zae_data_models import files

from taskrunner.graphdb import db

from ad_hoc.anonymization import catalog, utils


# %%
def log_progress(message):
    print(f'[anonymize] {message}', flush=True)


# %%
def run(floating_file_paths=None, *args):
    floating_file_paths = floating_file_paths or []
    log_progress('Starting anonymization run')
    anonymization_results = {}
    # Prepare anonymizer object to store all mappings
    anonymizer = utils.Anonymizer(seed=42)
    # Remove any existing files in the output folder to start from clean slate
    log_progress(f'Resetting output folder at {anonymizer.target_dir}')
    anonymizer.remove_files()
    anonymizer.generate_output_folder()

    # Create mappings for manually provided values
    anonymizer.process_manual_input()
    log_progress(f'Loaded {len(anonymizer.value_mapping)} mapping(s) from manual input')

    # Find all values to anonymize and create a mapping
    for evidence_set_type, file_type_configs in catalog.ANONYMIZATION_CATALOG.items():
        for evidence_file_type in file_type_configs:
            log_progress(f'Collecting values for {evidence_set_type}/{evidence_file_type}')
            anonymization_results[evidence_file_type] = anonymizer.collect_data_to_anonymize(
                evidence_set_type,
                evidence_file_type,
            )
            log_progress(
                f'Collected mappings for {evidence_set_type}/{evidence_file_type}: '
                f'total mappings: {len(anonymizer.value_mapping)}',
            )

    # Sort mapping by longest first
    anonymizer.value_mapping = {
        original_value: anonymizer.value_mapping[original_value]
        for original_value in sorted(anonymizer.value_mapping, key=len, reverse=True)
    }
    (anonymizer.target_dir / 'mappings.json').write_text(json.dumps(anonymizer.value_mapping, indent=4))
    log_progress(f'Wrote {len(anonymizer.value_mapping)} total mapping(s) to mappings.json')

    # Anonymize all files based on the generated anonymization mapping
    for evidence_set_type, file_type_configs in catalog.ANONYMIZATION_CATALOG.items():
        for evidence_file_type in file_type_configs:
            log_progress(f'Anonymizing files for {evidence_set_type}/{evidence_file_type}')
            anonymization_results[evidence_file_type] = anonymizer.perform_anonymization(
                evidence_set_type,
                evidence_file_type,
            )
            log_progress(f'Finished anonymizing files for {evidence_set_type}/{evidence_file_type}')

    log_progress('Anonymization run completed')

    # Collect all (evidence_set_type, evidence_file_type) tuples handled by the anonymization catalog
    # to identify any evidence files in the database that were not processed.
    cataloged_type_pairs = {
        (evidence_set_type, evidence_file_type)
        for evidence_set_type, file_types in catalog.ANONYMIZATION_CATALOG.items()
        for evidence_file_type in file_types
    }
    all_evidence_files = list(db.all_iter(files.EvidenceFile))

    unhandled = [
        ef
        for ef in all_evidence_files
        if (ef.identified_evidence_set_type, ef.identified_type) not in cataloged_type_pairs
    ]
    if unhandled:
        names = ', '.join(
            f'{Path(ef.path).name} ({ef.identified_evidence_set_type}/{ef.identified_type})' for ef in unhandled
        )
        log_progress(
            f'WARNING: {len(unhandled)} file(s) not covered by the anonymization catalog and were skipped: {names}',
        )

    if floating_file_paths:
        names = ', '.join(Path(p).name for p in floating_file_paths)
        log_progress(
            f'WARNING: {len(floating_file_paths)} floating file(s) not recognized by '
            f'discovery were not anonymized: {names}',
        )

    total_input = len({ef.path for ef in all_evidence_files})
    total_output = sum(1 for f in anonymizer.target_dir.rglob('*') if f.is_file() and f.name != 'mappings.json')
    if total_input != total_output:
        log_progress(
            f'WARNING: File count mismatch — {total_input} input evidence file(s) '
            f'but {total_output} anonymized output file(s)',
        )
    else:
        log_progress(f'File count check passed: {total_input} file(s) anonymized')

    return {'anonymization_done': anonymization_results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(['floating_files', 'raw_data_loading_metadata']))
