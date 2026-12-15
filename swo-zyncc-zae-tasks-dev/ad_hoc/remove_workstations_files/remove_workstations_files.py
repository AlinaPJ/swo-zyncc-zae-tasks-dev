# %%
"""Caution: This task will delete files."""

from taskrunner.consts import settings


def should_delete_file(file_path):
    """Check if any entry from the lowercase list of strings is found in the (lowercased) content of the file.

    This returns True if the file should be deleted.

    """
    workstations = [
        'manufacturer: vmware, inc.',
        'model: fzg1-4',
        'model: fzg1-5',
        'model: hp elitedesk',
        'model: hp elitebook',
        'model: hp pavilion',
        'model: hp zbook',
    ]
    content = file_path.read_text().lower()
    return any(workstation in content for workstation in workstations)


def main():
    """Go through all files in the given path and delete those that should be deleted."""
    path_to_folders = settings.input_path / 'path/to/cpuq/directory'

    count_deleted_files = 0
    for file_path in path_to_folders.iterdir():
        if file_path.is_file() and should_delete_file(file_path):
            file_path.unlink()
            count_deleted_files += 1

    return f'Number of deleted files: {count_deleted_files}'


if __name__ == '__main__':
    main()
