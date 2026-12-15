# %% [markdown]
# # Evidence files
#
# Finds and identifies all evidence files and floating files.
# Floating files are all non-evidence file files, except some specifically ignored files.

# %%
import hashlib

from pathlib import Path

from zae_data_models import files

from taskrunner.consts import settings
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from discovery.catalog import EVIDENCE_SETS_CATALOG
from discovery.utils import escape_unencodable_character, has_utf8_encoding_error
from raw_data_loading.utils import determine_encoding

# %%
INPUT = ['unloaded_evidence_sets']
OUTPUT = [
    'evidence_files',
    'floating_files',
    'empty_directories',
]

# %%
IGNORED_FILES = ['metadata.yml', '.DS_Store']
# Ignore files marked to be ignored in Zyncc Workflow
IGNORED_DIRECTORIES = {'ignored_files', 'project_ignored_files'}


# %%
def verify_existing_evidence_files(evidence_file_paths):
    """Check if evidence files already in database have matching file.

    When rerunning this task new data may have been added to the run,
    but existing evidence files should also still exist.

    """
    for evidence_file_path in evidence_file_paths:
        if not Path(evidence_file_path).is_file():
            raise FileNotFoundError(
                f"Unable to find evidence file: '{evidence_file_path}'. "
                'It appears in the database, but not on the file system.',
            )


# %%
def find_files(evidence_file_paths):
    """Find new evidence files in the given path.

    Args:
        evidence_file_paths (list): String paths of known evidence files which should not be found again.

    Returns:
        tuple with two lists, first the found potential new evidence file paths,
        second the list of found empty directories.

    """
    file_paths = []
    empty_directories = []
    for dirpath, dirnames, filenames in settings.input_path.walk():
        if dirpath != settings.input_path and not dirnames and not filenames:
            empty_directories.append(dirpath)
            continue

        file_paths.extend(
            dirpath / filename
            for filename in filenames
            if (
                filename not in IGNORED_FILES
                and not filename.startswith(('.', '~'))
                and str(dirpath / filename) not in evidence_file_paths
            )
        )

        # Set directories to recurse into, having removed those that should not be further inspected.
        dirnames[:] = [dirname for dirname in dirnames if dirname not in IGNORED_DIRECTORIES]
        dirnames[:] = [dirname for dirname in dirnames if not dirname.startswith('debug_Collection')]

    # Try to identify and flag any file path encoding issues
    bad_file_paths = set()
    problem_characters = set()

    unique_paths_to_check = {
        path_component for file_path in file_paths for path_component in [file_path, *file_path.parents]
    }

    for file_path in unique_paths_to_check:
        path_name = file_path.name
        encoding_error = has_utf8_encoding_error(path_name)
        if encoding_error:
            while encoding_error:
                problem_characters.add(
                    encoding_error.object[encoding_error.start].encode('unicode-escape').decode('utf-8'),
                )
                path_name = escape_unencodable_character(path_name, encoding_error.object[encoding_error.start])
                encoding_error = has_utf8_encoding_error(path_name)
            bad_file_paths.add(str(file_path).encode('unicode-escape').decode('utf-8'))

    # Collect all bad file paths into one exception message
    if bad_file_paths:
        bad_file_paths = ',\n'.join(bad_file_paths)
        raise ValueError(
            f'Discovered file paths with characters in them that will cause errors in future tasks: \n\n{bad_file_paths}\n\n'
            f'You will need to rename these folders to remove the following characters: {problem_characters}\n'
            'Note that these characters may not be "printable" so you may not be able to see them.',
        )

    return file_paths, empty_directories


# %%
def split_evidence_from_floating(file_paths, db_handler=db):
    """Find all files that match one of the evidence file regexes.

    Return all stored evidence files and the paths of the floating files.

    Floating files are all files not identified as an evidence file

    """
    evidence_files = []
    floating_file_paths = []

    catalog = EVIDENCE_SETS_CATALOG

    for path in file_paths:
        evidence_file_identity = identify_file(path, catalog)
        if evidence_file_identity:
            evidence_file = store_evidence_file(path, evidence_file_identity, db_handler=db_handler)
            evidence_files.append(evidence_file)
        else:
            floating_file_paths.append(str(path))
    return evidence_files, floating_file_paths


# %%
def identify_file(file_path, catalog):
    """Check which evidence set and file type match for the file path.

    Args:
        file_path: Path object for a file to be identified as some evidence file type.
        catalog: Catalog of evidence set types and evidence files, and how they can be identified.

    Returns the matched types and the first group of the regex,
    each regex must have one capturing group, which can sometimes be used to group evidence files.

    Returns None if nothing matched.

    """
    if file_path.name == 'Registry.xml':
        # Ignore Microsoft Registry.xml in FNMS GLAS outputs. These files are not loaded by ZAE,
        # but could be (incorrectly) identified with middleware registry.
        return None

    # TODO: Raise error if multiple types match for one file
    for evidence_set_type, evidence_set_config in catalog.items():
        for evidence_file_type, evidence_file_config in evidence_set_config['evidence_files'].items():
            match = evidence_file_config['regex'].fullmatch(file_path.name)
            startswith_conditions = evidence_file_config.get('startswith')
            if match and (not startswith_conditions or check_file_startswith(file_path, startswith_conditions)):
                return {
                    'format': evidence_file_config['format'],
                    'identified_evidence_set_type': evidence_set_type,
                    'identified_type': evidence_file_type,
                    'prefix': match.groupdict().get('prefix', ''),
                }


# %%
def check_file_startswith(file_path, startswith_conditions):
    for startswith_condition in startswith_conditions:
        # Determine encoding for more robustness
        encoding = determine_encoding(file_path)

        with file_path.open(errors='replace', encoding=encoding) as file:
            if file.read(len(startswith_condition)) == startswith_condition:
                return True

    return False


# %%
def determine_file_statistics(file_path: Path):
    """Determine file size and checksums.

    Before determining size and checksum the line endings are
    converted from Windows (CRLF) to Unix (LF). This may
    result in wrong file sizes for Windows generated files.
    However, should prevent bad checksums and sizes for Unix
    generated files whose line endings were inadvertently changed.

    """
    content = file_path.read_bytes()
    return {
        'line_count': len(content.splitlines()),
        'size': len(content),
        'md5': hashlib.md5(content).hexdigest(),
        'sha1': hashlib.sha1(content).hexdigest(),
    }


# %%
def store_evidence_file(file_path: Path, evidence_file_identity, db_handler=db):
    """Store an evidence file.

    Determine file statistics and add matched identity to the file.

    """
    # Only determine statistics for 'txt' format to support coverage and file hashes.
    # Those statistics are currently not used for other formats.
    if evidence_file_identity.pop('format') == 'txt':
        file_statistics = determine_file_statistics(file_path)
    else:
        file_statistics = {}

    evidence_file = files.EvidenceFile(
        name=file_path.name,
        path=str(file_path),
        **evidence_file_identity,
        **file_statistics,
    )
    db_handler.save(evidence_file)
    return evidence_file


# %%
def run(*args):
    evidence_file_paths = {evidence_file.path for evidence_file in db.all_iter(files.EvidenceFile)}

    verify_existing_evidence_files(evidence_file_paths)

    with db.create_batch() as batch_db:
        found_files, empty_directories = find_files(evidence_file_paths)
        evidence_files, floating_file_paths = split_evidence_from_floating(found_files, db_handler=batch_db)

    evidence_file_count = len(evidence_files)

    if empty_directories:
        empty_directories_count = len(empty_directories)
        report_result(
            count=empty_directories_count,
            status=Impact.WARNING,
            message=f'{empty_directories_count} empty directories found. {evidence_file_count} evidence file(s) found',
        )
    else:
        report_result(
            count=evidence_file_count,
            status=Impact.SUCCESS,
            message=f'{evidence_file_count} evidence file(s) found',
        )

    return {
        'evidence_files': evidence_files,
        'floating_files': floating_file_paths,
        'empty_directories': empty_directories,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
