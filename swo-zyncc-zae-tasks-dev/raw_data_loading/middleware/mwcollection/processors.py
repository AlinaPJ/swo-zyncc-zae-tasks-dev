# %%
import ntpath

import regex as re

from zae_data_models import generic

from taskrunner.graphdb import db

from raw_data_loading import base_processors
from raw_data_loading.middleware.mwcollection import regexes


def process_sorted_files(match, evidence_file):
    raw_model = generic.ProcessedMetadata(sorted_files_count=match.get('value'))
    base_processors.save_raw_model(raw_model, evidence_file)


def save_file_information_unix(match, evidence_file, mapping):
    unix_content = match.get('unix_files')
    unix_processed_file_groups = re.findall(regexes.PROCESSED_UNIX_FILES, unix_content, flags=re.MULTILINE)

    with db.create_batch() as batch_db:
        for path, name in unix_processed_file_groups:
            raw_model_file_information_windows = generic.File(path=path, name=name)
            base_processors.save_raw_model(raw_model_file_information_windows, evidence_file, db_handler=batch_db)

    # Listing directory

    listing_files_properties = re.findall(regexes.LISTING_FILE_UNIX, unix_content, flags=re.MULTILINE)

    for _, _, _, listing_info in listing_files_properties:
        listing_groups = listing_info.splitlines()[2:]
        for line in listing_groups:
            if line:
                line_elements = [element for element in line.split(' ') if element]
                kwargs = {
                    value: ' '.join(line_elements[slice(*key)]) if isinstance(key, tuple) else line_elements[key]
                    for key, value in mapping.items()
                }
                raw_model_listing_file_unix = generic.File(**kwargs)
                base_processors.save_raw_model(raw_model_listing_file_unix, evidence_file)

    # Catching situations that may occur in the output files:

    # Tar up

    listing_tar_up_files = re.findall(regexes.TAR_UP_UNIX, unix_content, flags=re.MULTILINE)
    if listing_tar_up_files:
        raw_model_file_information_unix = generic.File(name='file with Tar Up')
        base_processors.save_raw_model(raw_model_file_information_unix, evidence_file)

    # Getting Timestamp for

    listing_timestamp_files = re.findall(regexes.GETTING_TIMESTAMP_FOR_UNIX, unix_content, flags=re.MULTILINE)
    if listing_timestamp_files:
        raw_model_file_information_unix = generic.File(name='file with Getting Timestamp')
        base_processors.save_raw_model(raw_model_file_information_unix, evidence_file)

    # Tail

    listing_tail_files = re.findall(regexes.TAIL_UNIX, unix_content, flags=re.MULTILINE)
    if listing_tail_files:
        raw_model_file_information_unix = generic.File(name='file with Tail')
        base_processors.save_raw_model(raw_model_file_information_unix, evidence_file)

    # Copying file

    listing_copying_files = re.findall(regexes.COPYING_FILE_UNIX, unix_content, flags=re.MULTILINE)
    if listing_copying_files:
        raw_model_file_information_unix = generic.File(name='file with Copying')
        base_processors.save_raw_model(raw_model_file_information_unix, evidence_file)

    # Successful script run

    successful_run_match = re.search(regexes.SUCCESSFUL_SCRIPT_RUN_UNIX, unix_content)

    successful_run_model = generic.ProcessedMetadata(successful_script_run=successful_run_match.group('successful_run'))
    base_processors.save_raw_model(successful_run_model, evidence_file)


def save_file_information_windows(match, evidence_file):
    windows_content = match.get('windows_files')

    # Process file regexes
    file_name_groups = re.findall(regexes.FILE_NAME_WINDOWS, windows_content, flags=re.MULTILINE)

    with db.create_batch() as batch_db:
        for _, raw_path in file_name_groups:
            path = raw_path.replace('name=', '')
            _, tail = ntpath.split(path)
            raw_model_file_information_windows = generic.File(path=path, name=tail)
            base_processors.save_raw_model(raw_model_file_information_windows, evidence_file, db_handler=batch_db)

    # Process more file info, when it's the case... :)

    listing_file_groups = re.findall(regexes.LISTING_FILE_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_file_groups:
        raw_model_file_information_windows = generic.File(name='file with [LISTING_TAG_BEGIN]')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)

    # Catching situations that may occur in the output files:

    # Listing directory

    listing_directory_files = re.findall(regexes.LISTING_DIRECTORY_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_directory_files:
        raw_model_file_information_windows = generic.File(name='file with Listing directory')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)

    # Zip up

    listing_zip_up = re.findall(regexes.ZIP_UP_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_zip_up:
        raw_model_file_information_windows = generic.File(name='file with Zip up')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)

    # Getting Timestamp for

    listing_timestamp_files = re.findall(regexes.GETTING_TIMESTAMP_FOR_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_timestamp_files:
        raw_model_file_information_windows = generic.File(name='file with Getting Timestamp')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)

    # Tail

    listing_tail_files = re.findall(regexes.TAIL_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_tail_files:
        raw_model_file_information_windows = generic.File(name='file with Tail')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)

    # Copying File

    listing_copying_files = re.findall(regexes.COPYING_FILE_WINDOWS, windows_content, flags=re.MULTILINE)
    if listing_copying_files:
        raw_model_file_information_windows = generic.File(name='file with Copying File')
        base_processors.save_raw_model(raw_model_file_information_windows, evidence_file)
