# %%
"""Caution: This script will delete files listed in a provided .txt file."""

from pathlib import Path

from taskrunner.consts import settings


def main():
    # Read file names to delete from a .txt file
    files_to_delete = [line.strip() for line in Path('files_to_delete.txt').read_text().splitlines()]
    deleted_files = []
    missing_files = []
    count_deleted_files = 0
    count_missing_files = 0

    # Define the folder containing the files
    folder_path = settings.input_path / 'path/to/directory'

    for file_name in files_to_delete:
        file_path = folder_path / file_name
        if file_path.exists():
            # Uncomment after verifying file deletion expectations
            # file_path.unlink()  # Deletes the file
            deleted_files.append(file_name)
            count_deleted_files += 1
        else:
            missing_files.append(file_name)
            count_missing_files += 1
            print(f'File not found: {file_name}')

    print(f'Number of deleted files: {count_deleted_files}')
    print(f'Number of missing files: {count_missing_files}')
    # print("Deleted files:", deleted_files)
    print('Missing files:', missing_files)


if __name__ == '__main__':
    main()
