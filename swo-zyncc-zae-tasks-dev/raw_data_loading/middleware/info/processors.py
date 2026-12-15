# %%
import regex as re

from zae_data_models import generic, unix, windows

from raw_data_loading import base_processors
from raw_data_loading.middleware.info import regexes


def process_script_name(match, evidence_file):
    script_name = match.get('name')

    raw_model = generic.ProcessedMetadata(script_name=script_name)
    base_processors.save_raw_model(raw_model, evidence_file)

    if script_name.endswith('.js'):
        raw_model = windows.Win32OperatingSystem(cs_name=evidence_file.name.removesuffix('-info.txt'))
        base_processors.save_raw_model(raw_model, evidence_file)
    elif script_name.endswith('.sh'):
        raw_model = unix.Uname(n=evidence_file.name.removesuffix('-info.txt'))
        base_processors.save_raw_model(raw_model, evidence_file)


def process_os_name(match, evidence_file):
    os_name = match.get('os_name')
    name = evidence_file.name.removesuffix('-info.txt')

    if 'linux' in os_name.lower():
        raw_model = unix.Uname(n=name, s=os_name)
    if 'windows' in os_name.lower():
        raw_model = windows.Win32OperatingSystem(cs_name=name, caption=os_name)
    else:
        # Other, still store as Uname
        raw_model = unix.Uname(n=name, s=os_name)

    base_processors.save_raw_model(raw_model, evidence_file)


def process_script_version(match, evidence_file):
    raw_model = generic.ProcessedMetadata(script_version=match.get('version'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_script_command_options(match, evidence_file):
    raw_model = generic.ProcessedMetadata(script_command_options=match.get('command_options'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_script_command_user(match, evidence_file):
    raw_model = generic.ProcessedMetadata(script_command_user=match.get('user'))
    base_processors.save_raw_model(raw_model, evidence_file)


# TODO: store this in a dedicated model rather than generic.ProcessedMetadata
# Will have implications for other parts of the code where it's used
def process_available_drives_and_types_windows(match, evidence_file):
    body = match.get('body')

    filesystem_windows_groups = re.finditer(regexes.FILESYSTEM_WINDOWS_EACH, body, flags=re.MULTILINE)
    for filesystem_windows_group in filesystem_windows_groups:
        kwargs = filesystem_windows_group.groupdict()
        if 'nfs' in filesystem_windows_group.group('drive_type'):
            kwargs['nfs_available'] = True
        else:
            kwargs['nfs_available'] = False

        raw_model = generic.ProcessedMetadata(**kwargs)
        base_processors.save_raw_model(raw_model, evidence_file)


# TODO: store this in a dedicated model rather than generic.ProcessedMetadata
# Will have implications for other parts of the code where it's used
def process_available_drives_and_types_unix(match, evidence_file, regex_variant):
    body = match.get('body')

    filesystem_unix_groups = re.finditer(regex_variant, body, flags=re.MULTILINE)
    for filesystem_unix_group in filesystem_unix_groups:
        kwargs = filesystem_unix_group.groupdict()
        if regex_variant == regexes.FILESYSTEM_UNIX_EACH_1 and 'nfs' in filesystem_unix_group.group('type'):
            kwargs['nfs_available'] = True
        else:
            kwargs['nfs_available'] = False

        raw_model = generic.ProcessedMetadata(**kwargs)
        base_processors.save_raw_model(raw_model, evidence_file)


def process_search_start_date(match, evidence_file):
    raw_model = generic.ProcessedMetadata(search_start_date=match.get('date'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_search_finish_date(match, evidence_file):
    raw_model = generic.ProcessedMetadata(search_finish_date=match.get('date'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_search_nfs(match, evidence_file):
    raw_model = generic.ProcessedMetadata(search_nfs=match.get('value'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_script_filter_file_options(match, evidence_file):
    options = match.get('options')

    options_list = options.split('\n')
    for option in options_list:
        raw_model = generic.ProcessedMetadata(option=option)
        base_processors.save_raw_model(raw_model, evidence_file)


def process_process_info_windows(match, evidence_file):
    process_info_content = match.get('process_info_windows')
    process_info_groups = re.findall(
        regexes.ORACLE_PROCESS_INFO_WINDOWS_GROUPS,
        process_info_content,
        flags=re.MULTILINE,
    )

    for name, executable_path, command_line in process_info_groups:
        raw_model_process_info_windows = windows.Win32Process(
            commandline=command_line,
            name=name,
            executablepath=executable_path,
        )
        base_processors.save_raw_model(raw_model_process_info_windows, evidence_file)


def process_process_info_unix(match, evidence_file, mapping, hpux_mapping):
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    process_info_content = match.get('process_info_unix')
    process_info_groups = re.findall(regexes.ORACLE_PROCESS_INFO_UNIX_GROUP, process_info_content, flags=re.MULTILINE)
    for running_process in process_info_groups:
        lines = running_process.splitlines()
        previous_line = ''
        for line in lines:
            if 'process not running' not in line:
                if '--queryformat' in line:
                    previous_line = line
                    continue
                elif previous_line:
                    line = f'{previous_line} {line}'
                    previous_line = ''
                elements = [element for element in line.split(' ') if element]
                if elements:
                    if elements[4] in months:
                        # use custom mapping because the start field contains a space in HP-UX
                        kwargs = {
                            value: ' '.join(elements[slice(*key)]) if isinstance(key, tuple) else elements[key]
                            for key, value in hpux_mapping.items()
                        }
                    else:
                        kwargs = {
                            value: ' '.join(elements[slice(*key)]) if isinstance(key, tuple) else elements[key]
                            for key, value in mapping.items()
                        }
                    raw_model_process_info_unix = unix.Ps(**kwargs)
                    base_processors.save_raw_model(raw_model_process_info_unix, evidence_file)
    # Process last Process# groups
    process_info_last_groups = re.findall(
        regexes.ORACLE_PROCESS_INFO_UNIX_LAST_GROUPS,
        process_info_content,
        flags=re.MULTILINE,
    )

    previous_line = ''
    for running_process in process_info_last_groups:
        if running_process:
            lines = running_process.splitlines()
            for line in lines:
                if '--queryformat' in line:
                    previous_line = line
                    continue
                elif previous_line:
                    line = f'{previous_line} {line}'
                    previous_line = ''
                elements = [element for element in running_process.split(' ') if element]

                if elements:
                    if elements[4] in months:
                        # use custom mapping because the start field contains a space in HP-UX
                        mapping_items = hpux_mapping.items()
                    else:
                        mapping_items = mapping.items()

                    kwargs = {
                        value: ' '.join(elements[slice(*key)]) if isinstance(key, tuple) else elements[key]
                        for key, value in mapping_items
                    }

                    raw_model_process_info_unix = unix.Ps(**kwargs)
                    base_processors.save_raw_model(raw_model_process_info_unix, evidence_file)
