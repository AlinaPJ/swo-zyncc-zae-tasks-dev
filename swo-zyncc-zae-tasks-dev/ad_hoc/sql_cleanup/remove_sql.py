# %%
import regex as re

from taskrunner.consts import settings


def main():
    # Obtain path to SQL Removal directory
    path = settings.input_path / 'SQL_Removal'

    # Check if there is a single directory in SQL_Removal
    directories = [directory for directory in path.iterdir() if directory.is_dir()]
    if len(directories) != 1:
        raise RuntimeError(f'Found multiple directories in {path}')

    # Obtain the original directory and a list of all its subdirectories
    original_directory = directories[0]
    original_subdirectories = [directory for directory in original_directory.iterdir() if directory.is_dir()]

    # Obtain the target directory and ensure it exists (raises error if it already exists)
    normalised_directory = original_directory.parent / f'{original_directory.name} - SQL_Normalised'
    normalised_directory.mkdir()

    # For each subdirectory; read all files, change those where needed and save the results to
    # new files with the same names in the sql normalised subdirectory.
    for subdirectory in original_subdirectories:
        # Create directory to store the normalised files
        normalised_subdirectory_path = normalised_directory / subdirectory.name
        normalised_subdirectory_path.mkdir()

        # Obtain a list of the files in the original subdirectory
        files = [file for file in subdirectory.iterdir() if file.is_file()]

        for file in files:
            if file.name in ['desktop.ini', '.DS_Store', '__MACOSX']:
                continue

            normalised_lines = []

            # writing filtered lines to the new file
            flag = False
            lines = file.read_text(encoding='utf-8', errors='ignore').splitlines(keepends=True)

            for line in lines:
                if 'SQL> ' in line or '> \n' in line:
                    flag = True
                    continue

                if (
                    flag
                    and not line.strip(' ').split(' ')[0].isdigit()
                    and not re.match(r'\d{2}:\d{2}:\d{2}', line.strip(' ').split(' ')[0])
                ):
                    flag = False

                if not flag:
                    normalised_lines.append(line)

            (normalised_subdirectory_path / file.name).write_text(''.join(normalised_lines))


if __name__ == '__main__':
    main()
