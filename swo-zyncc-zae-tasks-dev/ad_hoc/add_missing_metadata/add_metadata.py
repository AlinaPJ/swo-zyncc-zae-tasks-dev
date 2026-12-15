# %%
import argparse
import csv
import os

from pathlib import Path

import yaml

try:
    from taskrunner.consts import settings as taskrunner_settings
except ModuleNotFoundError:
    taskrunner_settings = None


REPO_ROOT = Path(__file__).resolve().parents[3]


class FallbackSettings:
    input_path = REPO_ROOT / 'data' / 'input'
    current_user = {
        'name': os.environ.get('USER', 'Unknown'),
        'email': os.environ.get('ZAE_USER_EMAIL', 'unknown@example.com'),
    }


settings = taskrunner_settings or FallbackSettings()


SUPPORTED_ZYNCC_CSVS = (
    'zyncc_metadata.csv',
    'metadata.csv',
    'answer_files.csv',
    'upload_files.csv',
)

ARCHIVE_DIR_SUFFIXES = (
    '_7z',
    '_msg',
    '_rar',
    '_tar',
    '_tar_bz2',
    '_tar_gz',
    '_tar_lzma',
    '_tgz',
    '_zip',
    '_gz',
    '_bz2',
    '_tar_z',
)


def get_data_handler():
    return f'{settings.current_user["name"]} <{settings.current_user["email"]}>'


def metadata_template(filename, date, client, method, sources):
    return {
        'received': {
            'filename': filename,
            'date': date,
            'from': client,
            'method': method,
            'sources': sources,
        },
        'collection': {
            'method': 'Unknown',
            'name': None,
            'version': None,
        },
        'data_handler': get_data_handler(),
    }


def get_zyncc_csv_method(file_name):
    match file_name:
        case 'zyncc_metadata.csv' | 'metadata.csv' | 'answer_files.csv':
            return 'Zyncc Workflow'
        case 'upload_files.csv':
            return 'Zyncc Upload'
        case _:
            return None


def get_zyncc_csv_data(zyncc_csv_path):
    with zyncc_csv_path.open(newline='') as data_file:
        reader = csv.DictReader(data_file)
        if 'received_date' in reader.fieldnames:
            return [
                {
                    'file_name': row['file_name'],
                    'answer_date': row['received_date'],
                    'answered_by': row['received_from_name'],
                }
                for row in reader
            ]
        return list(reader)


def get_zyncc_csv_path(target_directory):
    if target_directory == target_directory.parent:
        return None

    for file_name in SUPPORTED_ZYNCC_CSVS:
        csv_path = target_directory / file_name
        if csv_path.is_file():
            return csv_path

    return get_zyncc_csv_path(target_directory.parent)


def get_relative_path(path, input_root):
    return str(path.relative_to(input_root))


def load_metadata(path):
    if not path.is_file():
        return None

    with path.open() as file_handle:
        data = yaml.safe_load(file_handle)
        return data if isinstance(data, dict) else None


def nearest_ancestor_metadata(directory, root_dir):
    parent = directory.parent
    while parent != parent.parent:
        metadata = load_metadata(parent / 'metadata.yml')
        if metadata:
            return metadata
        if parent == root_dir:
            break
        parent = parent.parent
    return None


def get_metadata_for_directory(target_directory, input_root):
    zyncc_csv_path = get_zyncc_csv_path(target_directory)
    sources = [get_relative_path(target_directory, input_root)]

    if zyncc_csv_path:
        return {
            'received': {
                'filename': target_directory.name,
                'sources': sources,
                'date': 'Unknown',
                'from': 'Unknown',
                'method': get_zyncc_csv_method(zyncc_csv_path.name) or 'Unknown',
                'files': get_zyncc_csv_data(zyncc_csv_path),
            },
            'collection': {
                'method': 'Unknown',
                'name': None,
                'version': None,
            },
            'data_handler': get_data_handler(),
        }

    parent_metadata = nearest_ancestor_metadata(target_directory, input_root)
    if parent_metadata:
        inherited_received = parent_metadata.get('received', {})
        inherited_sources = inherited_received.get('sources') or sources
        inherited_method = inherited_received.get('method', 'Unknown')
        inherited_date = inherited_received.get('date', 'Unknown')
        inherited_from = inherited_received.get('from', 'Unknown')

        return {
            'received': {
                'filename': target_directory.name,
                'date': inherited_date,
                'from': inherited_from,
                'method': inherited_method,
                'sources': inherited_sources,
            },
            'collection': parent_metadata.get(
                'collection',
                {
                    'method': 'Unknown',
                    'name': None,
                    'version': None,
                },
            ),
            'data_handler': parent_metadata.get('data_handler', get_data_handler()),
        }

    return metadata_template(
        filename=target_directory.name,
        date='Unknown',
        client='Unknown',
        method='Unknown',
        sources=sources,
    )


def generate_zyncc_metadata(target_directory, sources, dry_run):
    created = []
    for metadata_csv in target_directory.rglob('zyncc_metadata.csv'):
        with metadata_csv.open(newline='') as data_file:
            reader = csv.DictReader(data_file)
            assessment_bu_pairs = {(row.get('assessment'), row.get('BU')) for row in reader}

        if len(assessment_bu_pairs) != 1:
            continue

        assessment_name, business_unit = assessment_bu_pairs.pop()
        metadata_path = metadata_csv.parent / 'metadata.yml'
        if metadata_path.is_file():
            continue

        metadata = {
            'received': {
                'sources': sources,
            },
        }

        if assessment_name:
            metadata['assessment_name'] = assessment_name
        if business_unit:
            metadata['business_unit'] = business_unit

        if not dry_run:
            metadata_path.write_text(yaml.dump(metadata, default_flow_style=False))
        created.append(metadata_path)

    return created


def is_archive_output_directory(directory):
    name = directory.name.lower()
    return any(name.endswith(suffix) for suffix in ARCHIVE_DIR_SUFFIXES)


def has_direct_zyncc_csv(directory):
    return any((directory / file_name).is_file() for file_name in SUPPORTED_ZYNCC_CSVS)


def iter_candidate_directories(root_dir, include_all_dirs=False):
    directories = [
        root_dir,
        *sorted((path for path in root_dir.rglob('*') if path.is_dir()), key=lambda path: len(path.parts)),
    ]
    for directory in directories:
        metadata_path = directory / 'metadata.yml'
        if metadata_path.is_file():
            continue

        try:
            has_content = any(True for _ in directory.iterdir())
        except PermissionError:
            continue

        if not has_content:
            continue

        if include_all_dirs or is_archive_output_directory(directory) or has_direct_zyncc_csv(directory):
            yield directory


def add_missing_metadata(root_dir, dry_run=False, include_all_dirs=False):
    root_dir = root_dir.resolve()
    created = []

    for directory in iter_candidate_directories(root_dir, include_all_dirs=include_all_dirs):
        metadata = get_metadata_for_directory(directory, root_dir)
        metadata_path = directory / 'metadata.yml'

        if not dry_run:
            metadata_path.write_text(yaml.dump(metadata, default_flow_style=False))

        created.append(metadata_path)

    created.extend(generate_zyncc_metadata(root_dir, ['Unknown'], dry_run=dry_run))
    return created


def parse_args():
    parser = argparse.ArgumentParser(
        description='Create missing metadata.yml files for manually extracted runset directories.',
    )
    parser.add_argument(
        'directories',
        nargs='*',
        help='One or more directories to scan. Defaults to settings.input_path when omitted.',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Report metadata files that would be created without writing them.',
    )
    parser.add_argument(
        '--include-all-dirs',
        action='store_true',
        help='Create metadata for every non-empty directory (broader mode).',
    )
    return parser.parse_args()


def main(directories, dry_run=False, include_all_dirs=False):
    target_directories = (
        [Path(path).resolve() for path in directories] if directories else [settings.input_path.resolve()]
    )

    all_created = []
    for directory in target_directories:
        if not directory.exists() or not directory.is_dir():
            raise FileNotFoundError(f'Directory does not exist or is not a directory: {directory}')

        created = add_missing_metadata(directory, dry_run=dry_run, include_all_dirs=include_all_dirs)
        all_created.extend(created)

        print(f'[{directory}] Created {len(created)} metadata file(s).')

    if all_created:
        print('Sample created paths:')
        for path in all_created[:20]:
            print(path)
        if len(all_created) > 20:
            print(f'... and {len(all_created) - 20} more')
    else:
        print('No missing metadata files found.')

    return all_created


if __name__ == '__main__':
    # %%
    # Change the below variables before running from notebook or editor.
    USE_CLI_ARGS = False
    DIRECTORIES = []
    DRY_RUN = False
    INCLUDE_ALL_DIRS = False

    if USE_CLI_ARGS:
        args = parse_args()
        main(args.directories, dry_run=args.dry_run, include_all_dirs=args.include_all_dirs)
    else:
        print(f'Mode: {"DRY RUN (no changes)" if DRY_RUN else "LIVE (will write metadata.yml)"}')
        print(f'Include all directories: {INCLUDE_ALL_DIRS}')
        main(DIRECTORIES, dry_run=DRY_RUN, include_all_dirs=INCLUDE_ALL_DIRS)
