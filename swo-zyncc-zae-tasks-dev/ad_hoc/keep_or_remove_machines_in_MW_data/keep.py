# %%
"""Caution: This task will delete files."""

from pathlib import Path

from taskrunner.consts import settings


def main():
    names = [line.strip() for line in Path('to_keep_device_name.txt').read_text().splitlines()]
    kept_files = []
    count_kept_folders = 0
    count_deleted_folders = 0

    # Use the input_path from settings and create a new Path object with the desired directory path
    path_to_folders = settings.input_path / 'path/to/middleware/directory'

    for file_path in path_to_folders.iterdir():
        if file_path.is_dir():
            if file_path.name in names:
                kept_files.append(file_path.name)
                count_kept_folders += 1
            else:
                count_deleted_folders += 1
                # Uncomment the following lines after a first run, the idea is to have a dry run
                # first and verify that the number of folders to be deleted matches expectations
                # import shutil
                # shutil.rmtree(file_path)

    return f'Number of kept folders: {count_kept_folders}.\nNumber of deleted folders: {count_deleted_folders}'


if __name__ == '__main__':
    main()
