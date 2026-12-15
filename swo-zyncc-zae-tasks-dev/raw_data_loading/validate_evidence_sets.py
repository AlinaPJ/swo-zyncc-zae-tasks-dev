# %% [markdown]
# # Validate and report evidence sets
#
# Evidence sets are valid if:
# - none of the required evidence files are missing
# - all available evidence files are valid

# %%

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from discovery.catalog import EVIDENCE_SETS_CATALOG
from shared import raw_paths

# %%
INPUT = ['evidence_sets_to_load', 'skipped_evidence_files', 'validated_evidence_files']
OUTPUT = ['validated_evidence_sets']


# %%
def validate_evidence_set(evidence_set, skipped_evidence_files, validated_evidence_files):
    path_to_evidence_file = raw_paths.EvidenceSet.to_evidence_files
    evidence_files = db.get_related(evidence_set, path_to_evidence_file, inferred=False)
    evidence_files = [evidence_file for evidence_file in evidence_files if evidence_file not in skipped_evidence_files]
    found_evidence_file_types = {evidence_file.identified_type for evidence_file in evidence_files}
    found = len(found_evidence_file_types)

    evidence_files_config = EVIDENCE_SETS_CATALOG[evidence_set.type]['evidence_files']
    expected_evidence_file_types = set(evidence_files_config)
    total = len(expected_evidence_file_types)

    required_evidence_file_types = {
        evidence_file_type
        for evidence_file_type, evidence_file_config in evidence_files_config.items()
        if evidence_file_config.get('required', True)
    }

    missing_evidence_file_types = required_evidence_file_types - found_evidence_file_types

    if missing_evidence_file_types:
        # All required evidence files have to be present
        valid = False
        impact = Impact.ERROR
        reason = f'Missing required file types: {", ".join(missing_evidence_file_types)}'
    elif not all(validated_evidence_files[evidence_file]['valid'] for evidence_file in evidence_files):
        # All found evidence files have to be valid
        valid = False
        impact = Impact.ERROR
        reason = 'Not all evidence files were valid'
    else:
        valid = True
        impact = Impact.SUCCESS
        reason = None

    db.update(evidence_set._id, {'valid': valid})

    return {
        'valid': valid,
        'reason': reason,
        'impact': impact,
        'evidence_files': {evidence_file: validated_evidence_files[evidence_file] for evidence_file in evidence_files},
        'found_types': list(found_evidence_file_types),
        'not_found_types': list(expected_evidence_file_types - found_evidence_file_types),
        'found': found,
        'total': total,
    }


# %%
def run(evidence_sets_to_load, skipped_evidence_files, validated_evidence_files):
    validated_evidence_sets = {
        evidence_set_type: {
            evidence_set: validate_evidence_set(evidence_set, skipped_evidence_files, validated_evidence_files)
            for evidence_set in evidence_sets_to_load
            if evidence_set.type == evidence_set_type
        }
        for evidence_set_type in EVIDENCE_SETS_CATALOG
    }
    failure_count = sum(
        1
        for evidence_set_type in validated_evidence_sets.values()
        for value in evidence_set_type.values()
        if not value['valid']
    )

    if failure_count:
        try:
            failure_impact = max(
                value['impact'] for a_type in validated_evidence_sets.values() for value in a_type.values()
            )
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(count=failure_count, status=failure_impact, message=f'{failure_count} invalid evidence set(s)')

    return {'validated_evidence_sets': validated_evidence_sets}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
