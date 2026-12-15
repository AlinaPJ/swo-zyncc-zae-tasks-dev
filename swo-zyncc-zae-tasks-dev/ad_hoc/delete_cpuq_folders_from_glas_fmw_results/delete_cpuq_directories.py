# %%
"""Caution: This script will delete the CPUQ folders listed in a provided .txt file."""

from pathlib import Path

from taskrunner.consts import settings


def main():
    # Read folder paths to delete CPUQ folders from a .txt file
    folders_to_process = [line.strip() for line in Path('directories_to_delete_from.txt').read_text().splitlines()]
    deleted_folders = []
    missing_folders = []
    count_deleted_folders = 0
    count_missing_folders = 0
    print('Starting script...')

    # Define the base folder containing the files (and subfolders)
    base_folder_path = settings.input_path / 'path/to/middleware/directory'

    # Process each folder listed in the txt
    for folder_name in folders_to_process:
        cpuq_folder_path = base_folder_path / folder_name / 'CPUQ'
        if cpuq_folder_path.exists() and cpuq_folder_path.is_dir():
            # Uncomment after verifying folder deletion expectations
            # shutil.rmtree(cpuq_folder_path)  # Deletes the CPUQ folder
            deleted_folders.append(cpuq_folder_path)
            count_deleted_folders += 1
        else:
            missing_folders.append(cpuq_folder_path)
            count_missing_folders += 1
            print(f'CPUQ folder not found: {cpuq_folder_path}')

    # Summary
    print(f'Number of deleted CPUQ folders: {count_deleted_folders}')
    print(f'Number of missing CPUQ folders: {count_missing_folders}')
    # print('Deleted folders:', deleted_folders)
    # print('Missing folders:', missing_folders)


if __name__ == '__main__':
    main()
