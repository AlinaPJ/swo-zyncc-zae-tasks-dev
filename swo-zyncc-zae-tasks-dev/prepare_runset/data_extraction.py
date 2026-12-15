# %% [markdown]
# # Extract found received data
#
# Extract received data archives and copy received data files to the input directory.
# If archives contain more archived those are also extracted recursively.
# For the extracted or copied files metadata.yml files are created.

# %%
import contextlib
import csv
import email
import os
import shutil
import tarfile
import zipfile

from email.policy import default as email_default_policy
from pathlib import Path

import extract_msg
import py7zr
import rarfile
import yaml

from taskrunner.consts import settings
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

# %%
INPUT = ['received_data']
OUTPUT = ['copied_files', 'empty_archives', 'extracted_data', 'failed_archives', 'skipped_archives', 'skipped_files']


# %%
SUPPORTED_FORMATS = (
    '.7z',
    '.eml',
    '.msg',
    '.rar',
    '.tar',
    '.tar.bz2',
    '.tar.gz',
    '.tar.lzma',
    '.tgz',
    '.zip',
)
#: Columns that carry receipt details in the metadata CSVs of Zyncc Workflow and Zyncc Upload.
ZYNCC_CSV_RECEIPT_COLUMNS = frozenset({'received_date', 'received_from_name', 'uploaded_by', 'uploaded_date'})
#: Entry key and CSV column of the details stored for each file next to who and when.
DETAILED_COLUMNS = (('file_path', 'file_path'), ('method', 'transfer_method'))
#: Azure File system throws errors when creating a file or directory with one of the following names
#: Source of reserved names: https://learn.microsoft.com/en-us/rest/api/storageservices/Naming-and-Referencing-Shares--Directories--Files--and-Metadata#directory-and-file-names
UNSUPPORTED_AZURE_NAMES = {
    'aux',
    'clock$',
    'com0',
    'com1',
    'com¹',
    'com2',
    'com²',
    'com3',
    'com³',
    'com4',
    'com5',
    'com6',
    'com7',
    'com8',
    'com9',
    'con',
    'lpt0',
    'lpt1',
    'lpt¹',
    'lpt2',
    'lpt²',
    'lpt3',
    'lpt³',
    'lpt4',
    'lpt5',
    'lpt6',
    'lpt7',
    'lpt8',
    'lpt9',
    'nul',
    'prn',
}


# %%
def get_relative_path(path):
    try:
        return str(path.relative_to(settings.received_path))
    except ValueError:
        return str(path.relative_to(settings.input_path))


# %%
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
        'data_handler': f'{settings.current_user["name"]} <{settings.current_user["email"]}>',
    }


# %%
def get_zyncc_csv_method(file_name):
    match file_name:
        case 'zyncc_metadata.csv' | 'metadata.csv' | 'answer_files.csv':
            return 'Zyncc Workflow'
        case 'upload_files.csv':
            return 'Zyncc Upload'
        case _:
            return None


# %%
def get_zyncc_csv_path(target_directory):
    if target_directory == settings.input_path:
        return None
    elif (target_directory / 'zyncc_metadata.csv').is_file():
        return target_directory / 'zyncc_metadata.csv'
    elif (target_directory / 'metadata.csv').is_file():
        return target_directory / 'metadata.csv'
    elif (target_directory / 'answer_files.csv').is_file():
        return target_directory / 'answer_files.csv'
    elif (target_directory / 'upload_files.csv').is_file():
        return target_directory / 'upload_files.csv'
    else:
        return get_zyncc_csv_path(target_directory.parent)


# %%
def generate_zyncc_metadata(target_directory, sources):
    """Generate metadata YAML files in Zyncc Workflow assessment directories.

    The target_directory is recursively searched for `zyncc_metadata.csv` files.
    How each file was received is stored per file. Assessment, BU and the receipt details are stored for the
    directory only when all rows have the same values. Existing metadata.yml files are not overwritten.

    Args:
        target_directory (Path): The directory to recursively search for `zyncc_metadata.csv` files.
        sources (list): List of paths of all extracted archives which needed to be extracted
            to get to the current file.
    """
    for metadata_csv in target_directory.rglob('zyncc_metadata.csv'):
        with metadata_csv.open(newline='') as data_file:
            reader = csv.DictReader(data_file)
            assessment_bu_pairs = {(row.get('assessment'), row.get('BU')) for row in reader}
        metadata_path = Path(metadata_csv.parent / 'metadata.yml')
        if metadata_path.is_file():
            continue

        files = get_zyncc_csv_data(metadata_csv, detailed=True)
        received = {'sources': sources, 'method': get_zyncc_csv_method(metadata_csv.name), 'files': files}
        uniform_values = {
            'date': {(file.get('answer_date') or '')[:10] for file in files},
            'from': {file.get('answered_by') or '' for file in files},
            'method': {file.get('method') or '' for file in files},
        }
        for key, values in uniform_values.items():
            if len(values) == 1 and (value := next(iter(values))):
                received[key] = value

        metadata: dict[str, object] = {'received': received}

        if len(assessment_bu_pairs) == 1:
            assessment_name, business_unit = assessment_bu_pairs.pop()
            if assessment_name:
                metadata['assessment_name'] = assessment_name
            if business_unit:
                metadata['business_unit'] = business_unit

        metadata_path.write_text(yaml.dump(metadata, default_flow_style=False))


# %%
def get_zyncc_csv_data(zyncc_csv_path, detailed=False):
    """Read how each file was received from a Zyncc metadata CSV.

    The upload date and uploader are used when given, else the date and sender of receipt. The detailed
    variant adds the path of the file, relative to the CSV, and the transfer method.

    """
    with zyncc_csv_path.open(newline='') as data_file:
        reader = csv.DictReader(data_file)
        if ZYNCC_CSV_RECEIPT_COLUMNS.isdisjoint(reader.fieldnames or ()):
            return list(reader)

        return [
            {
                'file_name': row.get('file_name'),
                'answer_date': row.get('uploaded_date') or row.get('received_date'),
                'answered_by': row.get('uploaded_by') or row.get('received_from_name'),
                **({key: row[column] for key, column in DETAILED_COLUMNS if row.get(column)} if detailed else {}),
            }
            for row in reader
        ]


# %%
def get_metadata(target_directory, received_data, sources):
    """Get the contents for a metadata file for the target_directory."""
    zyncc_csv_path = get_zyncc_csv_path(target_directory)

    if len(sources) == 1:
        return {
            'received': {
                'filename': received_data.name,
                'sources': sources,
                'date': 'Unknown',
                'from': 'Unknown',
                **(
                    {
                        'method': get_zyncc_csv_method(zyncc_csv_path.name),
                        'files': get_zyncc_csv_data(zyncc_csv_path, detailed=True),
                    }
                    if zyncc_csv_path
                    else {
                        'method': 'Unknown',
                    }
                ),
            },
            'collection': {
                'method': 'Unknown',
                'name': None,
                'version': None,
            },
            'data_handler': f'{settings.current_user["name"]} <{settings.current_user["email"]}>',
        }
    elif zyncc_csv_path:
        files = get_zyncc_csv_data(zyncc_csv_path, detailed=True)
        matching_files = [
            file
            for file in files
            if (
                (zyncc_csv_path.parent / file['file_path']).resolve() == received_data.resolve()
                if file.get('file_path')
                else received_data.name == file.get('file_name')
            )
        ]
        if len(matching_files) == 1:
            file = matching_files[0]
            return metadata_template(
                filename=received_data.name,
                date=(file.get('answer_date') or 'Unknown')[:10],
                client=file.get('answered_by') or 'Unknown',
                method=file.get('method') or get_zyncc_csv_method(zyncc_csv_path.name) or 'Unknown',
                sources=sources,
            )

    return metadata_template(
        filename=received_data.name,
        date='Unknown',
        client='Unknown',
        method='Unknown',
        sources=sources,
    )


# %%
def filter_name(name):
    """Filter file paths/names to only include those that we want.

    This returns True for files we do want to extract.

    """
    return not (
        name.startswith(('__MACOSX', '.'))
        or '/.' in name
        or '\\.' in name
        or Path(name).stem.lower() in UNSUPPORTED_AZURE_NAMES
        or any(part.lower() in UNSUPPORTED_AZURE_NAMES for part in Path(name).parts)
    )


# %%
def filter_tarinfo(tarinfo):
    """Filter TarInfo objects to only include those that we want.

    Exclude anything that is not a file or directory.
    This returns True for files we do want to extract.

    """
    return filter_name(tarinfo.name) and (tarinfo.isfile() or tarinfo.isdir())


# %%
def normalize_zipinfo(zipinfo):
    """Ensure the zipinfo path is a unix path."""
    zipinfo.filename = zipinfo.filename.replace('\\', '/')
    return zipinfo


# %%
def normalize_tarinfo(tarinfo):
    """Ensure the tarinfo path is not an absolute path."""
    tarinfo.name = tarinfo.name.lstrip('./\\')
    return tarinfo


# %%
def filter_names(archive):
    """Filter members in a rarfile to exclude certain files."""
    return [name for name in archive.namelist() if filter_name(name)]


# %%
def filter_tar_members(members):
    """Filter members in a tarfile to exclude certain files."""
    return [normalize_tarinfo(member) for member in members if filter_tarinfo(member)]


# %%
def filter_zip_members(members):
    """Filter members in a zipfile to exclude certain files."""
    return [normalize_zipinfo(member) for member in members if filter_name(member.filename)]


# %%
def get_target_directory_name(received_data, parent):
    """Determine target directory to extract files into.

    Based on the parent directory (usually the directory where the archive is)
    and the name of the archive. Strip the extension from the archive to get a directory name.

    """
    for suffix in SUPPORTED_FORMATS:
        if received_data.name.endswith(suffix):
            return parent / received_data.name.removesuffix(suffix)

    return parent / received_data.name


# %%
def already_extracted(received_data, parent):
    """Determine if the target directory already exists.

    If it does, do not try to extract this archive again, it was probably already extracted

    """
    return get_target_directory_name(received_data, parent).is_dir()


def check_unarchived_files(expected_files, target_directory):
    """Check if all expected files were successfully unarchived into target directory."""
    for file in expected_files:
        if isinstance(file, tarfile.TarInfo):
            path = target_directory / file.name
        elif isinstance(file, zipfile.ZipInfo):
            path = target_directory / file.filename
        else:
            path = target_directory / file
        if not path.exists():
            raise RuntimeError(f'An error occurred during unarchiving of {path}')


# %%
def extract_tar(received_data, target_directory):
    """Extracts tar files."""
    with tarfile.open(received_data) as archive:
        expected_files = filter_tar_members(archive)
        archive.extractall(target_directory, members=expected_files, filter='data')
        check_unarchived_files(expected_files, target_directory)
    return None


def extract_zip(received_data, target_directory):
    """Extracts zip files."""
    with zipfile.ZipFile(received_data) as archive:
        expected_files = filter_zip_members(archive.infolist())
        archive.extractall(target_directory, members=expected_files)
        check_unarchived_files(expected_files, target_directory)
    return None


def extract_7z(received_data, target_directory):
    """Extracts 7z files."""
    with py7zr.SevenZipFile(received_data) as archive:
        targets = [name for name in archive.getnames() if filter_name(name)]
        archive.extract(target_directory, targets=targets)
        check_unarchived_files(targets, target_directory)
    return None


def extract_rar(received_data, target_directory):
    """Extracts rar files."""
    rarfile.tool_setup(unrar=False, unar=True, bsdtar=False, force=True)
    with rarfile.RarFile(received_data) as archive:
        expected_files = filter_names(archive)
        archive.extractall(target_directory, members=expected_files)
        check_unarchived_files(expected_files, target_directory)
    return None


def is_inline_msg_attachment(attachment):
    """Determine if an MSG attachment is inline (embedded in the email body).

    Inline attachments are images or objects referenced in the HTML body via Content-ID.
    These should not be extracted as separate files.

    """
    if attachment.hidden:
        return True
    content_id = attachment.contentId
    if not content_id:
        return False
    return bool(content_id.replace('\x00', '').strip())


def extract_outlook_msg(received_data, target_directory):
    """Extract outlook msg files.

    Extract and save all non-inline attachments found in the outlook file.
    Inline attachments (images/objects embedded in the email body) are skipped.

    """
    msgfile = extract_msg.openMsg(received_data, strict=True)
    for attachment in msgfile.attachments:
        if is_inline_msg_attachment(attachment):
            continue
        attachment.save(customPath=target_directory, useMsgFilename=True, extractEmbedded=True)
    msgfile.close()
    return None


def is_inline_eml_attachment(part):
    """Determine if an EML MIME part is inline (embedded in the email body).

    Inline attachments typically have a Content-ID and Content-Disposition of 'inline'
    (or no disposition at all). These are images or objects referenced in the HTML body.

    """
    content_disposition = part.get_content_disposition()
    content_id = part.get('Content-ID')

    if content_disposition == 'attachment':
        return False
    return content_id is not None


def extract_eml(received_data, target_directory):
    """Extract EML (RFC 822) email files.

    Extract and save all non-inline attachments found in the email file.
    Inline attachments (images/objects embedded in the email body) are skipped.
    Nested email messages (message/rfc822) are saved as .eml files for recursive extraction.

    """
    with received_data.open('rb') as f:
        msg = email.message_from_binary_file(f, policy=email_default_policy)

    for part in msg.iter_attachments():
        if is_inline_eml_attachment(part):
            continue

        filename = part.get_filename()
        content_type = part.get_content_type()

        # Handle nested email messages (message/rfc822)
        if content_type == 'message/rfc822':
            if not filename:
                filename = 'attached_message.eml'
            filepath = target_directory / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            payload = part.get_payload()
            if isinstance(payload, list):
                filepath.write_bytes(payload[0].as_bytes())
            else:
                filepath.write_text(str(payload))
            continue

        if not filename:
            continue
        if not filter_name(filename):
            continue

        filepath = target_directory / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        payload = part.get_payload(decode=True)
        if payload:
            filepath.write_bytes(payload)

    return None


def is_emlfile(filename):
    """Check if the file is a supported EML (RFC 822) email file."""
    if filename.suffix == '.eml':
        try:
            with filename.open('rb') as f:
                msg = email.message_from_binary_file(f, policy=email_default_policy)
            # A valid email should have at least some headers
            return msg.keys() != []
        except Exception:
            return False
    return False


def is_outlookfile(filename):
    """Check if the file is a supported Outlook msg file."""
    if filename.suffix == '.msg':
        with contextlib.suppress(extract_msg.exceptions.InvalidFileFormatError):
            with extract_msg.MSGFile(filename):
                pass
            return True
    return False


def get_archive_extractor(filename):
    """Determine which archive extractor to use for the given path.

    Args:
        filename: Path to an archive.

    """
    if is_outlookfile(filename):
        # Outlook files can also be identified as zipfiles
        # So check this first separately without considering other options.
        return extract_outlook_msg

    if is_emlfile(filename):
        return extract_eml

    extractors = (
        (tarfile.is_tarfile, extract_tar),
        (zipfile.is_zipfile, extract_zip),
        (py7zr.is_7zfile, extract_7z),
        (rarfile.is_rarfile, extract_rar),
    )
    if sum(type_identifier(filename) for type_identifier, _ in extractors) > 1:
        raise ValueError(
            f'Archive {filename} is identified as multiple types. Please contact the development team immediately! '
            'Please mention "ZAE-1066" when reporting this.',
        )

    for type_identifier, extractor in extractors:
        if type_identifier(filename):
            return extractor

    raise TypeError(f'Unknown file format for {filename}')


# %%
def extract_data(received_data, parent, sources, skipped_archives, empty_archives, failed_archives):
    """Recursively extract archives.

    Args:
        received_data: Path to the file to be extracted.
        parent: Path pointing to the directory in which the archive should be extracted.
        sources: List of paths of all extracted archives which needed to be extracted
            to get to the current file.
        skipped_archives: A list of already encountered archives which were not extracted
            because their target directory already existed. This list can be extended with
            new archives as they are encountered.
        empty_archives: A list of already encountered empty archives (zero bytes).
            This list can be extended with new empty archives as they are encountered.
        failed_archives: A list of archives that failed extraction. This list can be extended
            with new failed archives as they are encountered.

    """
    if not received_data.name.endswith(SUPPORTED_FORMATS):
        # Do not extract non-archive files
        return None

    # Determine path and name for directory to extract archive into
    target_directory = get_target_directory_name(received_data, parent)

    if not received_data.stat().st_size:
        # File is empty, nothing to extract
        empty_archives.append(received_data)
        return None
    elif already_extracted(received_data, parent):
        # Ensure directory does not already exist
        skipped_archives.append(received_data)
        return None
    else:
        target_directory.mkdir(parents=True)

    try:
        extractor = get_archive_extractor(received_data)
        extractor(received_data, target_directory)
        metadata = get_metadata(target_directory, received_data, sources)
        (target_directory / 'metadata.yml').write_text(yaml.dump(metadata, default_flow_style=False))
        # Generate additional metadata.yml for zyncc csv files in the target directory and its subdirectories.
        generate_zyncc_metadata(target_directory, sources)
    except Exception as error:
        # Track failed archive instead of crashing the entire pipeline
        failed_archives.append(
            {
                'path': received_data,
                'relative_path': get_relative_path(received_data),
                'error': str(error),
                'error_type': error.__class__.__name__,
            },
        )
        # Clean up partially created directory
        if target_directory.exists():
            shutil.rmtree(target_directory)
        return None  # Skip this archive and continue processing

    is_email_extractor = extractor in (extract_outlook_msg, extract_eml)
    if not received_data.is_relative_to(settings.received_path) and not is_email_extractor:
        # Remove archives after extraction, except the original received file or email messages
        received_data.unlink()
    elif received_data.is_relative_to(settings.received_path) and is_email_extractor:
        # Copy email message from received to input after extraction
        copy_file(received_data, settings.input_path)

    extracted_files = {
        extracted_file: extract_data(
            extracted_file,
            extracted_file.parent,
            [*sources, get_relative_path(extracted_file)],
            skipped_archives,
            empty_archives,
            failed_archives,
        )
        for extracted_file in target_directory.rglob('*')
        if extracted_file.is_file()
    }

    return extracted_files


# %%
def copy_file(source_path, target_dir):
    target_path = (target_dir / get_relative_path(source_path)).parent
    try:
        target_path.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)
    except OSError as error:
        raise RuntimeError(f'There was an error while trying to copy {source_path}') from error


# %%
def run(received_data):
    # Set umask to 0 to create files without denying permissions
    old_umask = os.umask(0)

    supported_archives = [path for path in received_data if path.name.endswith(SUPPORTED_FORMATS)]
    other_files = [path for path in received_data if path not in supported_archives]

    skipped_archives = []
    empty_archives = []
    failed_archives = []

    try:
        # Handle archives
        extracted_data = {
            supported_archive: extract_data(
                supported_archive,
                settings.input_path,
                [get_relative_path(supported_archive)],
                skipped_archives,
                empty_archives,
                failed_archives,
            )
            for supported_archive in supported_archives
            if not already_extracted(supported_archive, settings.input_path)
        }

        # Handle other files
        target_dir_for_files = settings.input_path / 'received'
        copied_files = {
            file: copy_file(file, target_dir_for_files)
            for file in other_files
            if not (target_dir_for_files / get_relative_path(file)).is_file()
        }
        skipped_files = [file for file in other_files if file not in copied_files]
        metadata_path = target_dir_for_files / 'metadata.yml'
        if copied_files and not metadata_path.is_file():
            metadata = metadata_template(
                filename=target_dir_for_files.name,
                date='Unknown',
                client='Unknown',
                method='Received',
                sources=['Unknown'],
            )
            metadata_path.write_text(yaml.dump(metadata, default_flow_style=False))

    finally:
        os.umask(old_umask)

    report_result(
        count=len(extracted_data) + len(copied_files),
        message=(
            f'{len(extracted_data)} received data files extracted. '
            f'{len(copied_files)} received data files were copied to {settings.input_path / "received"}.'
        ),
    )

    if empty_archives or skipped_archives or skipped_files:
        report_result(
            count=len(empty_archives) + len(skipped_archives) + len(skipped_files),
            status=Impact.ERROR,
            message=(
                f'Skipped copying {len(skipped_files)} files because target already existed. '
                f'Skipped extraction of {len(skipped_archives)} files because target directory already existed. '
                f'Ignored {len(empty_archives)} files because they are empty.'
            ),
        )

    if failed_archives:
        report_result(
            count=len(failed_archives),
            status=Impact.WARNING,
            message=(
                f'Failed to extract {len(failed_archives)} archive(s). Manual extraction needed. '
                f'Failed files: {", ".join(f["relative_path"] for f in failed_archives[:3])}'
                f'{"..." if len(failed_archives) > 3 else ""}. '
                f'Extract these manually, then re-run this task.'
            ),
        )

    return {
        'copied_files': copied_files,
        'empty_archives': empty_archives,
        'extracted_data': extracted_data,
        'failed_archives': failed_archives,
        'skipped_archives': skipped_archives,
        'skipped_files': skipped_files,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
