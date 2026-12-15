# %% [markdown]
# # Evidence sets
#
# Groups evidence files into evidence sets.

# %%
from collections import ChainMap
from itertools import groupby
from pathlib import Path

from yaml import safe_load
from zae_data_models import files, relations

from taskrunner.consts import settings
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.util import report_result

from discovery import grouper
from discovery.catalog import EVIDENCE_SETS_CATALOG

# %%
INPUT = ['evidence_files']
OUTPUT = ['evidence_sets']

MAX_LISTED_DIRECTORIES = 5


# %%
def group_evidence_files_into_evidence_sets(evidence_files, db_handler=db):
    """Group evidence files based on grouper functions.

    Save the EvidenceSet which groups the files, and relations to EvidenceFiles in it.

    """
    evidence_sets = []

    for key, group in groupby(sorted(evidence_files, key=evidence_set_group_key), key=evidence_set_group_key):
        group = list(group)
        evidence_set = store_evidence_set(*key, source_files=group, db_handler=db_handler)
        evidence_sets.append(evidence_set)

        for evidence_file in group:
            db_handler.save_relation(evidence_set, relations.Contains(), evidence_file)

    return evidence_sets


# %%
def evidence_set_group_key(evidence_file):
    """Calculate an evidence set groupby key for an evidence_file.

    The key should contain the path, type, and optional prefix/name for the EvidenceSet.

    """
    grouper = EVIDENCE_SETS_CATALOG[evidence_file.identified_evidence_set_type]['grouper']
    evidence_path = grouper(evidence_file)
    return (
        evidence_path,
        evidence_file.identified_evidence_set_type,
        evidence_file.prefix,
    )


# %%
def store_evidence_set(path: Path, evidence_set_type, prefix, source_files=(), db_handler=db):
    """Store an evidence set.

    Use either the prefix or name of the path as evidence set name.

    """
    metadata_kwargs = get_metadata(path, source_files)
    evidence_set = files.EvidenceSet(
        name=prefix or path.name,
        path=str(path),
        type=evidence_set_type,
        **metadata_kwargs,
    )
    db_handler.save(evidence_set)
    return evidence_set


# %%
@registered_lru_cache
def parse_metadata_file(metadata_path):
    """Load metadata file.

    Flatten nested structure, prefix keys of nested elements with key of parent.
    Convert all values to strings.

    """
    loaded_metadata = safe_load(metadata_path.read_bytes())
    if not isinstance(loaded_metadata, dict):
        raise TypeError(f"Metadata at '{metadata_path}' could not be parsed.")

    data = {}

    for key, value in loaded_metadata.items():
        if isinstance(value, dict):
            for subkey, subvalue in value.items():
                data[f'{key}_{subkey}'] = str(subvalue)
        else:
            data[key] = str(value)

    return data


# %%
def get_metadata(evidence_set_path: Path, source_files=()):
    """Parses metadata files, starting from path and all parents.

    Data from files closer to the path take precedence over data from files higher up. Also searches
    each source file's real parent directory and its parents, since a grouper may return a synthetic
    path (e.g. grouping by extracted tenant name, or a merged 'project_files' group) that has no
    metadata.yml of its own and whose parents don't cover the real metadata.yml files. If source files
    come from sibling directories, equally deep metadata files are considered in sorted path order.

    """
    source_directories = sorted({Path(source_file.path).parent for source_file in source_files}, key=str)

    metadata_directories = set()
    for path in [evidence_set_path, *source_directories]:
        relative_directory = path.relative_to(settings.input_path)
        if not path.is_dir():
            relative_directory = relative_directory.parent
        metadata_directories.update([relative_directory, *relative_directory.parents])

    metadata_paths = [
        settings.input_path / directory / 'metadata.yml'
        for directory in sorted(metadata_directories, key=lambda path: (-len(path.parts), str(path)))
        if (settings.input_path / directory / 'metadata.yml').is_file()
    ]

    if not metadata_paths:
        raise FileNotFoundError(f'Could not find a metadata file for the evidence set at {evidence_set_path}')

    metadata = ChainMap(*(parse_metadata_file(metadata_path) for metadata_path in metadata_paths))

    metadata_kwargs = {
        'business_unit': metadata.get('business_unit'),
        'collection_id': metadata.get('collection_id'),
        'collection_method': metadata['collection_method'],
        'collection_name': metadata.get('collection_name', f'Unknown {metadata["collection_method"]} name'),
        'collection_version': metadata.get('collection_version', f'Unknown {metadata["collection_method"]} version'),
        'data_handler': metadata['data_handler'],
        'received_date': metadata['received_date'],
        'received_filename': metadata['received_filename'],
        'received_from': metadata['received_from'],
        'received_method': metadata['received_method'],
    }

    return metadata_kwargs


# %%
def has_data_rows(csv_path):
    with csv_path.open(newline='') as csv_file:
        next(csv_file, None)
        return next(csv_file, None) is not None


# %%
def find_stale_receipt_metadata(evidence_files):
    """Find zyncc_metadata.csv files with data whose metadata.yml beside them lists no files.

    This is metadata generated before it stored how each file was received.

    """
    stale_files = []
    for evidence_file in evidence_files:
        if evidence_file.identified_type != 'zyncc_metadata':
            continue

        csv_path = Path(evidence_file.path)
        metadata_path = csv_path.parent / 'metadata.yml'
        if metadata_path.is_file() and has_data_rows(csv_path):
            received = (safe_load(metadata_path.read_bytes()) or {}).get('received') or {}
            if not received.get('files'):
                stale_files.append(csv_path)

    return sorted(stale_files)


# %%
def run(evidence_files):
    with db.create_batch() as batch_db:
        evidence_sets = group_evidence_files_into_evidence_sets(evidence_files, db_handler=batch_db)

    has_unassigned_microsoft_data = any(
        evidence_set.type == 'microsoft' and evidence_set.path == str(settings.input_path)
        for evidence_set in evidence_sets
    )
    has_separate_project_files_group = any(
        evidence_set.type == 'microsoft' and evidence_set.name == grouper.PROJECT_FILES_GROUP_NAME
        for evidence_set in evidence_sets
    )

    messages = []
    if has_separate_project_files_group:
        messages.append(
            'Multiple tenants were identified under "assessments": data not tied to one tenant '
            '("project_files", or a file sitting directly inside "assessments") could not be linked '
            'to one of them, so it was treated as a separate tenant.',
        )
    if has_unassigned_microsoft_data:
        messages.append(
            'Some Microsoft data was not provided through Zyncc Workflow (or sits outside the '
            '"assessments" directory found elsewhere in the input): those files were consolidated '
            'into a single evidence set.',
        )
    if stale_files := find_stale_receipt_metadata(evidence_files):
        listed = ', '.join(
            str(csv_path.parent.relative_to(settings.input_path)) for csv_path in stale_files[:MAX_LISTED_DIRECTORIES]
        )
        more = (
            f' and {len(stale_files) - MAX_LISTED_DIRECTORIES} more'
            if len(stale_files) > MAX_LISTED_DIRECTORIES
            else ''
        )
        messages.append(
            f'{len(stale_files)} zyncc_metadata.csv file(s) have no received details per file in the metadata.yml '
            f'beside them, so Date Received, Received From and Source stay empty for their files ({listed}{more}). '
            'To regenerate the metadata, remove the extracted archive that contains them from the input '
            'directory and run prepare_runset again.',
        )

    if messages:
        report_result(
            count=len(evidence_sets),
            status=Impact.ERROR if has_unassigned_microsoft_data else Impact.WARNING,
            message=f'{" ".join(messages)} {len(evidence_sets)} evidence set(s) found.',
        )
    else:
        report_result(count=len(evidence_sets), message=f'{len(evidence_sets)} evidence set(s) found')

    return {
        'evidence_sets': evidence_sets,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
