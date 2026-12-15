# %%
from pathlib import Path

from taskrunner.consts import settings

from inventory.utils import MIDDLEWARE_PREFIXES, MIDDLEWARE_SUFFIXES


def file_is_evidence_set(evidence_file):
    return Path(evidence_file.path)


def parent_directory(evidence_file):
    return Path(evidence_file.path).parent


def rvtools_grouper(evidence_file):
    if evidence_file.path.endswith('.xlsx'):
        return file_is_evidence_set(evidence_file)
    else:
        return parent_directory(evidence_file)


def lansweeper_grouper(evidence_file):
    """Group lansweeper files appropriately.

    - xlsx files (export_*.xlsx): Each file is its own evidence set
    - csv files: Group by parent directory (multiple CSVs from same export together)
    """
    if evidence_file.path.endswith('.xlsx'):
        return file_is_evidence_set(evidence_file)
    else:
        return parent_directory(evidence_file)


def mwcollection_grouper(evidence_file):
    for path in reversed(Path(evidence_file.path).relative_to(settings.input_path).parents):
        if path.name.startswith(MIDDLEWARE_PREFIXES) and path.name.endswith(MIDDLEWARE_SUFFIXES):
            return settings.input_path / path

    raise ValueError(f'Unable to determine evidence set path for {evidence_file.path}')


#: Name of the Evidence Set that 'project_files' data gets when it can't be linked to a single
#: tenant (multiple tenants found under 'assessments').
PROJECT_FILES_GROUP_NAME = 'project_files'


def microsoft_parent_directory(evidence_file):
    """Group Microsoft M365 files by tenant.

    Data delivered through Zyncc Workflow contains an `assessments` directory in each project;
    each of its immediate child directories is one assessment. Assessments are grouped by their
    original folder so separate business-unit assessments are not merged based on similar tenant
    names or delivery/product codes.

    A sibling 'project_files' directory (next to 'assessments') holds project-level data. Its files
    join the assessment's Evidence Set only when exactly one assessment directory exists in that
    project's 'assessments' directory; otherwise they get their own Evidence Set. A file directly
    inside 'assessments' is handled the same way (see `discovery/evidence_sets.py::run` for the
    resulting warning).

    If the file is outside both 'assessments' and its sibling 'project_files' directory (e.g. a
    different, older-style delivery mixed into the same run), it is grouped into a single
    Evidence Set for the whole run instead of blocking the run.
    """
    evidence_path = Path(evidence_file.path)
    assessments_directory = find_assessments_directory(evidence_path)

    if assessments_directory is not None:
        relative_path = evidence_path.relative_to(assessments_directory)
        if len(relative_path.parts) < 2:
            return resolve_project_files_group(assessments_directory)

        return assessments_directory / relative_path.parts[0]

    project_files_directory = find_project_files_directory(evidence_path)
    if project_files_directory is not None:
        assessments_directory = find_sibling_assessments_directory(project_files_directory)
        if assessments_directory is not None:
            return resolve_project_files_group(assessments_directory)

    return settings.input_path


def find_assessments_directory(path):
    """Find the nearest ancestor named 'assessments' for a path."""
    for parent in path.parents:
        if parent.name.lower() == 'assessments':
            return parent

    return None


def find_project_files_directory(path):
    """Find the nearest ancestor named 'project_files' for a path."""
    for parent in path.parents:
        if parent.name.lower() == 'project_files':
            return parent

    return None


def find_sibling_assessments_directory(project_files_directory):
    """Find an 'assessments' directory alongside a project's 'project_files' directory."""
    return next(
        (
            path
            for path in sorted(project_files_directory.parent.iterdir())
            if path.is_dir() and path.name.lower() == 'assessments'
        ),
        None,
    )


def resolve_project_files_group(assessments_directory):
    """Group project-level data with the only assessment, or keep it separate otherwise."""
    assessments = assessment_folder_names(assessments_directory)

    if len(assessments) == 1:
        return assessments_directory / assessments[0]

    return assessments_directory / PROJECT_FILES_GROUP_NAME


def assessment_folder_names(assessments_directory):
    """Return eligible immediate assessment-folder names in sorted order."""
    return sorted(
        path.name
        for path in assessments_directory.iterdir()
        if (
            path.is_dir()
            and path.name not in {'ignored_files', 'project_ignored_files'}
            and not path.name.startswith('debug_Collection')
        )
    )
