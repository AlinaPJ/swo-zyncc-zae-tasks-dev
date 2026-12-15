# %%
import logging

from datetime import datetime
from zipfile import ZipFile

from taskrunner.consts import settings

logger = logging.getLogger('zae')

# %%
# Change the below variables to the appropriate value before running
client_name = ''
ignore_existing = True  # Whether to ignore existing files in `data/input_snapshots/`


# %%
def main(client_name, ignore_existing):
    if not client_name:
        raise ValueError('Please change the client_name variable to the appropriate value')

    target_directory = settings.input_path.parent / 'input_snapshots'
    if target_directory.exists() and any(target_directory.iterdir()) and not ignore_existing:
        raise FileExistsError(
            f'The target directory "{target_directory}" is not empty. To proceed anyway, set ignore_existing=True',
        )

    target_directory.mkdir(exist_ok=True)
    archive_name = f'{client_name}_RunSet_{datetime.now().strftime("%Y%m%d_%H%M%S")}.zip'
    zip_file_path = target_directory / archive_name

    with ZipFile(zip_file_path, 'w', strict_timestamps=False) as zip_file:
        for file in settings.input_path.rglob('*'):
            zip_file.write(file, file.relative_to(settings.input_path))

    return zip_file_path


if __name__ == '__main__':
    new_file = main(client_name, ignore_existing)

    logger.warning(f'A copy of the current input directory has been saved to {new_file}')
