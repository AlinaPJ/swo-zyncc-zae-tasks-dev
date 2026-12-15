# %%
from contextlib import suppress
from io import StringIO
from itertools import groupby
from textwrap import dedent
from typing import get_args

import regex as re

from pandas import read_csv, read_fwf
from yaml import safe_load
from zae_data_models import generic, relations, unix, windows

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions
from raw_data_loading.cpu_queries.lms_cpuq import regexes


def process_cpuinfo(match, evidence_file, model, mapping):
    body = match['body']
    # Replace quadruple newline with double newline (e.g. between sections with same 'processor' value)
    body = body.replace('\n\n\n\n', '\n\n')
    blocks = body.split('\n\n')
    with db.create_batch() as batch_db:
        for block in blocks:
            # Unwrap block, remove newlines before lines which do not contain a colon
            block = ''.join(f'\n{line}' if ':' in line else line for line in block.splitlines()).strip()

            kwargs = base_processors.read_yaml_like(block, mapping)
            # If cpu info has 'flags' or 'bugs', split it into a list of strings
            for key in ['flags', 'bugs']:
                if key in kwargs:
                    kwargs[key] = kwargs[key].split(' ')
            raw_model = model(**kwargs)
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)


def process_lparstat_iw(match, evidence_file, model, mapping):
    body = match['body']
    kwargs = base_processors.read_yaml_like(body, mapping)
    raw_model = model(**kwargs)
    base_processors.save_raw_model(raw_model, evidence_file)


def process_script_version(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(script_version=match['version'])
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_script_name(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(script_name=match.get('name'))
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_script_version_and_name(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(
        script_version=match['version'],
        script_name=match['name'],
    )
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_script_user(match, evidence_file):
    user = match['user']

    whoami = unix.Whoami(user=user)
    base_processors.save_raw_model(whoami, evidence_file)

    # Also store in ProcessedMetadata for reporting
    raw_model_processed_metadata = generic.ProcessedMetadata(user=user)
    base_processors.save_raw_model(raw_model_processed_metadata, evidence_file)


def process_script_date(match, evidence_file):
    script_date = match['date']

    raw_model = unix.Date(date=script_date)
    base_processors.save_raw_model(raw_model, evidence_file)

    # Also store in ProcessedMetadata for reporting
    raw_model_processed_metadata = generic.ProcessedMetadata(date=script_date)
    base_processors.save_raw_model(raw_model_processed_metadata, evidence_file)


def process_windows_script_date(match, evidence_file):
    script_date = match.get('better_date')

    if script_date is None:
        script_date_part = match['date']
        script_time_part = match['time']

        if script_date_part is None or script_time_part is None:
            raise exceptions.SectionNotFoundError('No match found for the subregexes')

        script_date = f'{script_date_part} {script_time_part}'

    raw_model = unix.Date(date=script_date)
    base_processors.save_raw_model(raw_model, evidence_file)

    # Also store in ProcessedMetadata for reporting
    raw_model_processed_metadata = generic.ProcessedMetadata(date=script_date)
    base_processors.save_raw_model(raw_model_processed_metadata, evidence_file)


def process_machine_os_release(match, evidence_file):
    machine_name = match['machine']
    os_name = match['os_name']
    os_release = match['os_release']

    if os_name == 'AIX':
        os_version, _, os_release = os_release.partition('.')
        uname = unix.Uname(n=machine_name, s=os_name, r=os_release, v=os_version)
        base_processors.save_raw_model(uname, evidence_file)
    else:
        uname = unix.Uname(n=machine_name, s=os_name, r=os_release)
        base_processors.save_raw_model(uname, evidence_file)


def process_prtdiag(match, evidence_file, mappings):
    body = match.get('body')

    if 'prtdiag can only be run in the global zone' in body:
        return None

    # Find submatches
    memory_size_subsection = re.search(regexes.PRTDIAG_MEMORY_SIZE, body, flags=re.MULTILINE)
    system_configuration_subsection = re.search(regexes.PRTDIAG_SYSTEM_CONFIGURATION, body, flags=re.MULTILINE)
    bios_configuration_subsection = re.search(regexes.PRTDIAG_BIOS_CONFIGURATION, body, flags=re.MULTILINE)
    bmc_configuration_subsection = re.search(regexes.PRTDIAG_BMC_CONFIGURATION, body, flags=re.MULTILINE)
    system_clock_frequency_subsection = re.search(regexes.PRTDIAG_SYSTEM_CLOCK_FREQUENCY, body, flags=re.MULTILINE)
    onboard_devices_subsection = re.search(regexes.PRTDIAG_ONBOARD_DEVICES, body, flags=re.MULTILINE)
    fru_status_subsection = re.search(regexes.PRTDIAG_FRU_STATUS, body, flags=re.MULTILINE)

    memory_size = memory_size_subsection.group('memory_size') if memory_size_subsection else None
    bios_config = bios_configuration_subsection.group('bios_configuration') if bios_configuration_subsection else None
    bmc_config = bmc_configuration_subsection.group('bmc_configuration') if bmc_configuration_subsection else None
    system_clock_frequency = (
        system_clock_frequency_subsection.group('system_clock_frequency') if system_clock_frequency_subsection else None
    )
    onboard_devices = (
        onboard_devices_subsection.group('onboard_devices').splitlines() if onboard_devices_subsection else []
    )
    fru_status = fru_status_subsection.group('fru_status') if fru_status_subsection else None
    system_configuration = (
        system_configuration_subsection.group('system_configuration') if system_configuration_subsection else None
    )

    cpuq_prtdiag_raw_model = mappings['prtdiag']['model'](
        memory_size=memory_size,
        bios_configuration=bios_config,
        bmc_configuration=bmc_config,
        fru_status=fru_status,
        onboard_devices=onboard_devices,
        system_clock_frequency=system_clock_frequency,
        system_configuration=system_configuration,
    )
    base_processors.save_raw_model(cpuq_prtdiag_raw_model, evidence_file)

    # Virtual CPUs subsection

    virtual_cpus_subsection = re.search(regexes.PRTDIAG_VIRTUAL_CPUS, body, flags=re.MULTILINE)

    if virtual_cpus_subsection:
        virtual_cpus_model = mappings['virtual_cpus']['model']
        virtual_cpus_mapping = mappings['virtual_cpus']['mapping']

        virtual_cpus_dict = virtual_cpus_subsection.groupdict()
        virtual_cpus_data = base_processors.process_table(virtual_cpus_dict)

        for instance in virtual_cpus_data.itertuples(index=False, name=virtual_cpus_model.__name__):
            kwargs = {value: getattr(instance, key.replace(' ', '_')) for key, value in virtual_cpus_mapping.items()}
            virtual_cpu_raw_model = virtual_cpus_model(**kwargs)
            base_processors.save_raw_model(virtual_cpu_raw_model, evidence_file)
            db.save_relation(cpuq_prtdiag_raw_model, relations.Contains(), virtual_cpu_raw_model)

    # CPUs subsection

    cpus_headers = {
        'cpus_v1': r' +E\$ +CPU +CPU +Temperature\nCPU +Freq +Size +Implementation +Mask +Die +Amb. +Status +Location',
        'cpus_v2': r' +Run +E\$ +CPU +CPU +\nBrd +CPU +MHz +MB +Impl. +Mask +',
        'cpus_v3': r' + CPU + CPU +Run +L2\$ +CPU +CPU +\nLSB +Chip +ID +MHz +MB +Impl. +Mask',
        'cpus_v4': r' +E\$ +CPU +CPU\nCPU +Freq +Size +Implementation +Mask +Status +Location',
    }
    for variant, header in cpus_headers.items():
        cpus_information_match = re.search(regexes.PRTDIAG_CPUS.format(header=header), body, flags=re.MULTILINE)
        if cpus_information_match:
            cpus_model = mappings[variant]['model']
            cpus_mapping = mappings[variant]['mapping']
            cpus_lines = cpus_information_match.group('body').splitlines()

            for cpu_line in cpus_lines:
                elements = [element for element in cpu_line.split(' ') if element]

                if elements:
                    kwargs = {
                        value: ' '.join(elements[slice(*key)]) if isinstance(key, tuple) else elements[key]
                        for key, value in cpus_mapping.items()
                    }
                    if variant == 'cpus_v2':
                        kwargs['frequency'] = f'{kwargs["frequency"]} MHz'
                        kwargs['e_size'] = f'{kwargs["e_size"]}MB'
                    elif variant == 'cpus_v3':
                        kwargs['frequency'] = f'{kwargs["frequency"]} MHz'
                        kwargs['l2_cache_size'] = f'{kwargs["l2_cache_size"]}MB'

                    cpus_raw_model = cpus_model(**kwargs)
                    base_processors.save_raw_model(cpus_raw_model, evidence_file)
                    db.save_relation(cpuq_prtdiag_raw_model, relations.Contains(), cpus_raw_model)

    # Memory Device Sockets subsection

    # TODO: Parsing this section needs improvement

    # memory_device_sockets_subsection = re.search(regexes.PRTDIAG_MEMORY_DEVICE_SOCKETS, body, flags=re.MULTILINE)

    # if memory_device_sockets_subsection:
    #     memory_device_sockets_lines = memory_device_sockets_subsection.group('memory_device_sockets').splitlines()[2:]
    #     for memory_device_sockets_line in memory_device_sockets_lines:
    #         memory_device_sockets_info = [element for element in memory_device_sockets_line.split('  ') if element is not None]
    #         device_type = memory_device_sockets_info[0]
    #         status_and_set = memory_device_sockets_info[1].split()
    #         status = status_and_set[0]
    #         device_set = status_and_set[-1]
    #         device_locator = memory_device_sockets_info[2].strip()
    #         bank_locator = memory_device_sockets_info[-1]

    #         memory_device_socket_raw_model = unix.PrtdiagMemoryDeviceSocket(
    #             device_type=device_type,
    #             status=status,
    #             device_set=device_set,
    #             device_locator=device_locator,
    #             bank_locator=bank_locator,
    #         )
    #         db.save_relation(cpuq_prtdiag_raw_model, relations.Contains(), memory_device_socket_raw_model)

    # IO Device subsection

    headers = {
        'variant_1': r'Bus +Freq +Slot \+ +Name \+ *\nType +MHz +Status +Path +Model *',
        'variant_2': r'Slot \+ +Bus +Name \+ +Model +Max Speed +Cur Speed *\nStatus +Type +Path +/Width +/Width *',
        'variant_3': r'Slot \+ +Bus +Name \+ +Model +Speed *\nStatus +Type +Path *',
    }

    for variant, header in headers.items():
        io_device_subsection = re.search(regexes.PRTDIAG_IO_DEVICES.format(header=header), body, flags=re.MULTILINE)

        if not io_device_subsection:
            continue

        io_device_lines = io_device_subsection.group('io_devices').splitlines()

        if variant == 'variant_1':
            top_lines = io_device_lines[::3]
            bottom_lines = io_device_lines[1::3]
        else:
            top_lines = io_device_lines[::2]
            bottom_lines = io_device_lines[1::2]

        for top_line, bottom_line in zip(top_lines, bottom_lines, strict=True):
            top_elements = re.sub('  +', '  ', top_line.strip()).split('  ')
            bottom_elements = bottom_line.strip().split('  ')

            top_kwargs, bottom_kwargs = prtdiag_io_devices_parsing(variant, top_elements, bottom_elements)

            io_device_model = mappings['io_device']['model']
            io_device_raw_model = io_device_model(**top_kwargs, **bottom_kwargs)
            db.save_relation(cpuq_prtdiag_raw_model, relations.Contains(), io_device_raw_model)

    # Environmental Status Subsection - this section is not processed, only matched

    environmental_status_subsection = re.search(regexes.PRTDIAG_ENVIRONMENTAL_STATUS, body, flags=re.MULTILINE)
    if environmental_status_subsection:
        pass

    # Upgradeable Slot Subsection - this section is not processed, only matched

    upgradeable_slot_subsection = re.search(regexes.PRTDIAG_UPGRADEABLE_SLOTS, body, flags=re.MULTILINE)
    if upgradeable_slot_subsection:
        pass

    # Memory Configuration Segment Table subsection - this section is not processed, only matched

    memory_configuration_segment_table_subsection = re.search(
        regexes.PRTDIAG_MEMORY_CONFIG_SEGMENT_TABLE,
        body,
        flags=re.MULTILINE,
    )
    if memory_configuration_segment_table_subsection:
        pass

    # Memory Configuration Bank Table subsection - this section is not processed, only matched

    memory_configuration_bank_table = re.search(regexes.PRTDIAG_MEMORY_CONFIG_BANK_TABLE, body, flags=re.MULTILINE)
    if memory_configuration_bank_table:
        pass

    # Memory Configuration Memory Module Group subsection - this section is not processed, only matched

    memory_configuration_memory_module_group_subsection = re.search(
        regexes.PRTDIAG_MEMORY_CONFIG_MEMORY_MODULE_GROUPS,
        body,
        flags=re.MULTILINE,
    )
    if memory_configuration_memory_module_group_subsection:
        pass

    # Processor Sockets subsection

    processor_sockets_subsection = re.search(regexes.PRTDIAG_PROCESSOR_SOCKETS, body, flags=re.MULTILINE)
    if processor_sockets_subsection:
        processor_sockets = processor_sockets_subsection.group('processor_sockets')
        processor_sockets_lines = re.finditer(
            regexes.PRTDIAG_PROCESSOR_SOCKETS_LINE,
            processor_sockets,
            flags=re.MULTILINE,
        )
        for processor_sockets_line in processor_sockets_lines:
            version, location_tag = processor_sockets_line.group('version', 'location_tag')
            processor_socket_raw_model = unix.PrtdiagProcessorSocket(version=version, location_tag=location_tag)
            db.save_relation(cpuq_prtdiag_raw_model, relations.Contains(), processor_socket_raw_model)


def prtdiag_io_devices_parsing(variant, top_elements, bottom_elements):
    if variant == 'variant_1':
        if len(top_elements) == 5:
            top_kwargs = {
                'bus_type': top_elements[0],
                'freq_mhz': top_elements[1],
                'slot': top_elements[2],
                'name': top_elements[3],
                'model': top_elements[4],
            }
        elif len(top_elements) == 4:
            top_kwargs = {
                'bus_type': top_elements[0],
                'freq_mhz': top_elements[1],
                'slot': top_elements[2],
                'name': top_elements[3],
            }
        else:
            raise exceptions.MappingKeyNotFoundError(
                f'Unable to parse data for top_elements: "{top_elements}", unknown mapping.',
            )

        bottom_kwargs = {
            'status': bottom_elements[0],
            'path': bottom_elements[1],
        }

    elif variant == 'variant_2':
        if len(top_elements) == 6:
            top_kwargs = {
                'slot': top_elements[0],
                'bus_type': top_elements[1],
                'name': top_elements[2],
                'model': top_elements[3],
                'max_speed_per_width': none_if_dashed(top_elements[4]),
                'current_speed_per_width': none_if_dashed(top_elements[5]),
            }
        elif len(top_elements) == 5 and ' ' not in top_elements[0] and len(top_elements[3].split()) in [1, 2, 3]:
            top_kwargs = {
                'slot': top_elements[0],
                'bus_type': top_elements[1],
                'name': top_elements[2],
                'current_speed_per_width': none_if_dashed(top_elements[4]),
            }
            split_elements = top_elements[3].split()
            if len(split_elements) == 3:
                additional_fields = {
                    'model': ' '.join(split_elements[0:2]),
                    'max_speed_per_width': none_if_dashed(split_elements[2]),
                }
            elif len(split_elements) == 2:
                additional_fields = {
                    'model': top_elements[3].split()[0],
                    'max_speed_per_width': none_if_dashed(split_elements[1]),
                }
            elif len(split_elements) == 1:
                additional_fields = {
                    'model': None,
                    'max_speed_per_width': none_if_dashed(top_elements[3]),
                }
            top_kwargs.update(additional_fields)
        elif len(top_elements) == 5 and len(top_elements[0].split()) == 2:
            top_kwargs = {
                'slot': top_elements[0].split()[0],
                'bus_type': top_elements[0].split()[1],
                'name': top_elements[1],
                'model': top_elements[2],
                'max_speed_per_width': none_if_dashed(top_elements[3]),
                'current_speed_per_width': none_if_dashed(top_elements[4]),
            }
        elif len(top_elements) == 4 and len(top_elements[0].split()) == 2 and len(top_elements[2].split()) in [1, 2]:
            top_kwargs = {
                'slot': top_elements[0].split()[0],
                'bus_type': top_elements[0].split()[1],
                'name': top_elements[1],
            }
            if len(top_elements[2].split()) == 1:
                additional_fields = {
                    'max_speed_per_width': none_if_dashed(top_elements[2]),
                    'current_speed_per_width': none_if_dashed(top_elements[3]),
                }
            elif len(top_elements[2].split()) == 2:
                additional_fields = {
                    'model': top_elements[2].split()[0],
                    'max_speed_per_width': none_if_dashed(top_elements[2].split()[1]),
                    'current_speed_per_width': none_if_dashed(top_elements[3]),
                }
            top_kwargs.update(additional_fields)
        elif len(top_elements) == 4 and len(top_elements[0].split()) == 2 and len(top_elements[2].split()) == 3:
            top_kwargs = {
                'slot': top_elements[0].split()[0],
                'bus_type': top_elements[0].split()[1],
                'name': top_elements[1],
                'current_speed_per_width': none_if_dashed(top_elements[3]),
            }
            split_elements = top_elements[2].split()
            if len(split_elements) == 3:
                additional_fields = {
                    'model': ' '.join(split_elements[0:2]),
                    'max_speed_per_width': none_if_dashed(split_elements[2]),
                }
            else:
                raise exceptions.MappingKeyNotFoundError(
                    f'Unable to parse data for top_elements: "{top_elements}", unknown mapping.',
                )
            top_kwargs.update(additional_fields)
        elif len(top_elements) == 3:
            top_kwargs = {
                'slot': top_elements[0].split()[0],
                'bus_type': top_elements[0].split()[1],
                'name': top_elements[0].split()[2],
                'max_speed_per_width': none_if_dashed(top_elements[1]),
                'current_speed_per_width': none_if_dashed(top_elements[2]),
            }
        else:
            raise exceptions.MappingKeyNotFoundError(
                f'Unable to parse data for top_elements: "{top_elements}", unknown mapping.',
            )

        if len(bottom_elements) == 2:
            bottom_kwargs = {
                'status': bottom_elements[0],
                'path': bottom_elements[1],
            }
        elif len(bottom_elements) == 1 and bottom_elements[0].startswith('/'):
            bottom_kwargs = {
                'status': None,
                'path': bottom_elements[0],
            }
        else:
            bottom_kwargs = {
                'status': bottom_elements[0],
                'path': None,
            }

    elif variant == 'variant_3':
        if len(top_elements) in [4, 5] and 'PCIX' not in top_elements[0]:
            top_kwargs = {
                'slot': top_elements[0],
                'bus_type': top_elements[1],
                'name': top_elements[2],
            }
            if len(top_elements) == 5:
                additional_fields = {
                    'model': top_elements[3],
                    'speed': top_elements[4],
                }
            elif len(top_elements) == 4:
                additional_fields = {
                    'model': None,
                    'speed': none_if_dashed(top_elements[3]),
                }
            top_kwargs.update(additional_fields)
        elif len(top_elements) == 3 and 'PCIX' in top_elements[0]:
            top_kwargs = {
                'slot': top_elements[0].replace('PCIX', ''),
                'bus_type': top_elements[0][top_elements[0].find('PCIX') :],
                'name': top_elements[1],
                'speed': none_if_dashed(top_elements[2]),
            }
        elif len(top_elements) == 3 and 'PCIE' in top_elements[0]:
            top_kwargs = {
                'slot': top_elements[0].replace('PCIE', ''),
                'bus_type': top_elements[0][top_elements[0].find('PCIE') :],
                'name': top_elements[1],
                'speed': none_if_dashed(top_elements[2]),
            }
        elif len(top_elements) == 3 and 'NIUSL' in top_elements[1]:
            top_kwargs = {
                'slot': top_elements[0],
                'bus_type': top_elements[1][top_elements[1].find('NIUSL') :].strip(),
                'name': top_elements[1].replace('NIUSL', '').strip(),
                'speed': none_if_dashed(top_elements[2]),
            }
        elif len(top_elements) == 2 and 'NIUMX' not in top_elements[0]:
            top_kwargs = {
                'slot': top_elements[0].split()[0],
                'bus_type': top_elements[0].split()[1],
                'name': top_elements[0].split()[2],
                'speed': none_if_dashed(top_elements[1]),
            }
        elif len(top_elements) == 2 and 'NIUMX' in top_elements[0]:
            top_kwargs = {
                'slot': top_elements[0].partition(' ')[0].replace('NIUMX', ''),
                'bus_type': top_elements[0].partition(' ')[0][top_elements[0].partition(' ')[0].find('NIUMX') :],
                'name': top_elements[0].partition(' ')[2],
                'speed': none_if_dashed(top_elements[1]),
            }
        else:
            raise exceptions.MappingKeyNotFoundError(
                f'Unable to parse data for top_elements: "{top_elements}", unknown mapping.',
            )

        if len(bottom_elements) >= 2:
            bottom_kwargs = {
                'status': bottom_elements[0],
                'path': bottom_elements[-1],
            }
        else:
            bottom_kwargs = {
                'path': bottom_elements[0],
                'status': None,
            }
    else:
        raise RuntimeError('Unexpected value for variant.')

    return top_kwargs, bottom_kwargs


def process_dmidecode_1_and_4(match, evidence_file, model, mapping):
    dmidecode_processor_content = match['dmidecode_processor']
    dmidecode_system_content = match['dmidecode_system']

    # Find submatches
    try:
        processor_groups = re.search(
            regexes.DMIDECODE_TYPE4,
            dmidecode_processor_content,
            flags=re.MULTILINE,
        ).groupdict()
        system_groups = re.search(regexes.DMIDECODE_TYPE1, dmidecode_system_content, flags=re.MULTILINE).groupdict()
    except AttributeError:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    dmidecode = processor_groups.get('dmidecode')
    smbios = processor_groups.get('smbios')

    # DMIDECODE Type Processor records

    raw_model_dmidecode = unix.Dmidecode(dmidecode=dmidecode, smbios=smbios)
    base_processors.save_raw_model(raw_model_dmidecode, evidence_file)

    dmi_table_type1_record = unix.DmiTable(dmi_type='1', decoded_dmi_type='System Information')
    dmi_type1_decoded_values = unix.DmiType1DecodedValues(
        manufacturer=system_groups.get('manufacturer'),
        product_name=system_groups.get('product_name'),
    )

    base_processors.save_raw_model(dmi_table_type1_record, evidence_file)
    base_processors.save_raw_model(dmi_type1_decoded_values, evidence_file)

    db.save_relation(raw_model_dmidecode, relations.Contains(), dmi_table_type1_record)
    db.save_relation(dmi_table_type1_record, relations.Contains(), dmi_type1_decoded_values)

    if 'body' in processor_groups:
        dmi_records = [group.splitlines() for group in processor_groups['body'].strip().split('\n\n')]

        for dmi_record in dmi_records:
            try:
                groups = re.search(
                    regexes.DMIDECODE_TYPE4_DECODING_LINE1,
                    dmi_record[0],
                    flags=re.MULTILINE,
                ).groupdict()
            except AttributeError:
                raise exceptions.SectionNotFoundError('No match found for the subregexes')

            dmi_table_type4_record = unix.DmiTable(
                decoded_dmi_type=dmi_record[1],
                **groups,
            )
            base_processors.save_raw_model(dmi_table_type4_record, evidence_file)
            db.save_relation(raw_model_dmidecode, relations.Contains(), dmi_table_type4_record)

            # Strip the first two lines from the record and where applicable add tabs to parse the rest as YAML.
            cpuq_decoded_values = [
                f'- {cpuq_decoded_value.strip()}'
                if ':' not in cpuq_decoded_value.strip()
                else cpuq_decoded_value.strip()
                for cpuq_decoded_value in dmi_record[2:]
            ]
            # Add hyphens for the indented parts to make them YAML lists.
            cpuq_decoded_values_yaml = '\n'.join(cpuq_decoded_values)
            # Add quotes around values to prevent issues with reserved characters like the colon.
            cpuq_decoded_values_yaml = re.sub(r': (.+)\n', r': "\1"\n', cpuq_decoded_values_yaml)
            cpuq_decoded_values_dict = safe_load(cpuq_decoded_values_yaml)

            with db.create_batch() as batch_db:
                kwargs = {}
                for key, kwarg in mapping.items():
                    # These kwargs should be a list of strings
                    if kwarg in ['flags', 'characteristics']:
                        # Fall back to empty list if 'None'
                        value = cpuq_decoded_values_dict.get(key, [])
                        if not isinstance(value, list):
                            value = []
                        kwargs[kwarg] = value
                    else:
                        with suppress(KeyError):
                            # Ensure the value is a string, some values are interpreted as int
                            kwargs[kwarg] = str(cpuq_decoded_values_dict[key])
                dmi_type4_decoded_values = model(**kwargs)
                base_processors.save_raw_model(dmi_type4_decoded_values, evidence_file, batch_db)
                batch_db.save_relation(dmi_table_type4_record, relations.Contains(), dmi_type4_decoded_values)


def process_dmidecode_full_table(match, evidence_file, model, mapping):
    dmidecode_processor_content = match['dmidecode_processor']
    dmidecode_system_content = match['dmidecode_system']
    dmidecode = match['dmidecode']
    smbios = match['smbios']

    # Find submatches
    try:
        system_groups = re.search(regexes.DMIDECODE_TYPE1, dmidecode_system_content, flags=re.MULTILINE).groupdict()
        dmi_table_type1_groups = re.search(
            regexes.DMIDECODE_TABLE,
            dmidecode_system_content,
            flags=re.MULTILINE,
        ).groupdict()
    except AttributeError:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    # DMIDECODE Type Processor records
    dmi_records = re.split(r'\n(?=Handle)', dmidecode_processor_content.strip())

    raw_model_dmidecode = unix.Dmidecode(dmidecode=dmidecode, smbios=smbios)
    base_processors.save_raw_model(raw_model_dmidecode, evidence_file)

    dmi_table_type1_record = unix.DmiTable(
        handle=dmi_table_type1_groups.get('handle'),
        dmi_type=dmi_table_type1_groups.get('dmi_type'),
        size=dmi_table_type1_groups.get('size'),
        decoded_dmi_type=dmi_table_type1_groups.get('decoded_dmi_type'),
    )
    # TODO: extend dmi_type1 with all reported fields in processing and data model
    dmi_type1_decoded_values = unix.DmiType1DecodedValues(
        manufacturer=system_groups.get('manufacturer'),
        product_name=system_groups.get('product_name'),
    )

    base_processors.save_raw_model(dmi_table_type1_record, evidence_file)
    base_processors.save_raw_model(dmi_type1_decoded_values, evidence_file)

    db.save_relation(raw_model_dmidecode, relations.Contains(), dmi_table_type1_record)
    db.save_relation(dmi_table_type1_record, relations.Contains(), dmi_type1_decoded_values)

    for dmi_record in dmi_records:
        dmi_table_type4_groups = re.search(regexes.DMIDECODE_TABLE, dmi_record, flags=re.MULTILINE).groupdict()
        dmi_record_lines = dmi_record.splitlines()
        dmi_table_type4_record = unix.DmiTable(
            handle=dmi_table_type4_groups.get('handle'),
            dmi_type=dmi_table_type4_groups.get('dmi_type'),
            size=dmi_table_type4_groups.get('size'),
            decoded_dmi_type=dmi_table_type4_groups.get('decoded_dmi_type'),
        )
        base_processors.save_raw_model(dmi_table_type4_record, evidence_file)
        db.save_relation(raw_model_dmidecode, relations.Contains(), dmi_table_type4_record)

        # Strip the first three lines from the record to parse the rest as YAML.
        cpuq_decoded_values = dmi_record_lines[3:]
        # Add hyphens for the indented parts to make them YAML lists
        cpuq_decoded_values_yaml = dedent('\n'.join(cpuq_decoded_values)).replace('\t', '- ')
        # Add quotes around values to prevent issues with reserved characters like the colon.
        cpuq_decoded_values_yaml = re.sub(r': (.+)\n', r': "\1"\n', cpuq_decoded_values_yaml)
        cpuq_decoded_values_dict = safe_load(cpuq_decoded_values_yaml)

        with db.create_batch() as batch_db:
            kwargs = {}
            for key, kwarg in mapping.items():
                # These kwargs should be a list of strings
                if kwarg in ['flags', 'characteristics']:
                    # Fall back to empty list if 'None'
                    value = cpuq_decoded_values_dict.get(key, [])
                    if not isinstance(value, list):
                        value = []
                    kwargs[kwarg] = value
                else:
                    with suppress(KeyError):
                        # Ensure the value is a string, some values are interpreted as int
                        kwargs[kwarg] = str(cpuq_decoded_values_dict[key])
            dmi_type4_decoded_values = model(**kwargs)
            base_processors.save_raw_model(dmi_type4_decoded_values, evidence_file, batch_db)
            batch_db.save_relation(dmi_table_type4_record, relations.Contains(), dmi_type4_decoded_values)


def vm_cfg_processor(match, evidence_file, model, mapping):
    vm_cfg_match = match['vmcfg']
    vm_cfg_sections = re.finditer(regexes.VMCFG_SECTION_EACH, vm_cfg_match, flags=re.MULTILINE)

    for vm_cfg_section in vm_cfg_sections:
        ovm_config_file, vm_cfg_group = vm_cfg_section.group('ovm_config_file', 'vmcfg_body')
        vm_cfg_group_lines = vm_cfg_group.splitlines()
        vm_cfg_group_elements = {'OVM Config File': ovm_config_file.replace("'", '')}

        for line in vm_cfg_group_lines:
            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()

            if key in ['vif', 'disk', 'pci']:
                vm_cfg_group_elements[key] = value.strip('][').replace("'", '').split(', ')
            elif key == 'vfb':
                vm_cfg_group_elements[key] = value.strip('][').replace("'", '').split(',')
            else:
                vm_cfg_group_elements[key] = value.replace("'", '')

        kwargs = {value: vm_cfg_group_elements[key] for key, value in mapping.items() if key in vm_cfg_group_elements}

        vm_cfg_model = model(**kwargs)
        base_processors.save_raw_model(vm_cfg_model, evidence_file)


def process_uuid_from_dmi_decode(match, evidence_file):
    dmi_type1_decoded_values = unix.DmiType1DecodedValues(uuid=match['uuid'])
    base_processors.save_raw_model(dmi_type1_decoded_values, evidence_file)


def xm_info_processor(match, evidence_file, model, mapping):
    xm_info_match = match['xm']
    xm_info_lines = xm_info_match.splitlines()

    xm_info_mapped = {}
    for line in xm_info_lines:
        key, _, value = line.partition(' : ')
        stripped_key = key.strip()
        xm_info_mapped[stripped_key] = value.strip()

    kwargs = {value: xm_info_mapped[key] for key, value in mapping.items() if key in xm_info_mapped}
    xm_info_model = model(**kwargs)
    base_processors.save_raw_model(xm_info_model, evidence_file)


def xm_vcpu_list_processor(match, evidence_file, model, mapping):
    # TODO: revise the storing to the DB as cpu_affinity with entry 'any cpu' only stores 'any' to the DB
    xm_vcpu_match = match['body']
    xm_vcpu_lines = xm_vcpu_match.splitlines()

    for line in xm_vcpu_lines:
        line_elements = line.split()
        xm_vcpu_mapped = {value: line_elements[key] for key, value in mapping.items()}
        xm_vcpu_model = model(**xm_vcpu_mapped)
        base_processors.save_raw_model(xm_vcpu_model, evidence_file)


def process_aix_prtconf(match, evidence_file, mappings):
    prtconf_content = match['body']

    general_information_match = re.search(regexes.PRTCONF_GENERAL_INFO, prtconf_content, flags=re.MULTILINE)
    network_information_match = re.search(regexes.PRTCONF_NETWORK_INFO_GROUP, prtconf_content, flags=re.MULTILINE)
    paging_space_information_match = re.search(
        regexes.PRTCONF_PAGING_SPACE_INFO_GROUP,
        prtconf_content,
        flags=re.MULTILINE,
    )
    volume_groups_information_match = re.search(
        regexes.PRTCONF_VOLUME_GROUPS_INFO_GROUP,
        prtconf_content,
        flags=re.MULTILINE,
    )
    installed_resource_list_match = re.search(
        regexes.PRTCONF_INSTALLED_RESOURCES_LIST_GROUP,
        prtconf_content,
        flags=re.MULTILINE,
    )

    try:
        general_information_body = general_information_match.groupdict()['body']
        network_information_body = network_information_match.groupdict()['body']
        paging_space_information_body = paging_space_information_match.groupdict()['body']
        volume_groups_information_body = volume_groups_information_match.groupdict()['body']
        installed_resource_list_group = installed_resource_list_match.groupdict()
    except AttributeError:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    # Drop lines not containing a colon
    general_information_body_yaml = ''.join(
        line for line in general_information_body.splitlines(keepends=True) if ':' in line
    )
    network_information_body_yaml = ''.join(
        line for line in network_information_body.splitlines(keepends=True) if ':' in line
    )
    paging_space_information_body_yaml = ''.join(
        line for line in paging_space_information_body.splitlines(keepends=True) if ':' in line
    )

    general_information_kwargs = base_processors.read_yaml_like(
        general_information_body_yaml,
        mappings['general_information'],
    )
    general_information_model = unix.Prtconf(**general_information_kwargs)

    base_processors.save_raw_model(general_information_model, evidence_file)

    network_information_kwargs = base_processors.read_yaml_like(
        network_information_body_yaml,
        mappings['network_information'],
    )
    network_information_model = unix.PrtconfNetworkInformation(**network_information_kwargs)

    base_processors.save_raw_model(network_information_model, evidence_file)
    db.save_relation(general_information_model, relations.Contains(), network_information_model)

    paging_space_information_kwargs = base_processors.read_yaml_like(
        paging_space_information_body_yaml,
        mappings['paging_space_information'],
    )
    paging_space_information_model = unix.PrtconfPagingSpaceInformation(**paging_space_information_kwargs)

    base_processors.save_raw_model(paging_space_information_model, evidence_file)
    db.save_relation(general_information_model, relations.Contains(), paging_space_information_model)

    # Process Installed resources list group

    installed_resource_model_architecture = installed_resource_list_group['model_architecture']
    installed_resource_model_implementation = installed_resource_list_group['model_implementation']
    installed_resource_body = installed_resource_list_group['body']

    installed_resource_list_model = unix.PrtconfInstalledResourceList(
        model_architecture=installed_resource_model_architecture,
        model_implementation=installed_resource_model_implementation,
    )

    base_processors.save_raw_model(installed_resource_list_model, evidence_file)
    db.save_relation(general_information_model, relations.Contains(), installed_resource_list_model)

    # Process installed_resource_body

    installed_resource_list = [element.split('  ') for element in installed_resource_body.splitlines()]

    for installed_resource in installed_resource_list:
        # Split status indicator and resource identifier
        col01, _, col02 = installed_resource[0].partition(' ')
        # Get middle column, if there is a value there
        col03 = next((element.strip() for element in installed_resource[1:-1] if element.strip()), None)
        # Get the last column, the description
        col04 = installed_resource[-1].strip()

        installed_resource_model = unix.PrtconfInstalledResourceListDetails(
            col01=col01,
            col02=col02,
            col03=col03,
            col04=col04,
        )
        base_processors.save_raw_model(installed_resource_model, evidence_file)
        db.save_relation(installed_resource_list_model, relations.Contains(), installed_resource_model)

    inactive_vgs_match = re.search(regexes.PRTCONF_INACTIVE_VGS, volume_groups_information_body, flags=re.MULTILINE)

    if inactive_vgs_match:
        inactive_vgs = inactive_vgs_match.groupdict().get('body')
        inactive_vgs_list = inactive_vgs.splitlines()
        for inact_vgs in inactive_vgs_list:
            inactive_vgs_model = unix.PrtconfInactiveVgs(name=inact_vgs)
            base_processors.save_raw_model(inactive_vgs_model, evidence_file)
            db.save_relation(general_information_model, relations.Contains(), inactive_vgs_model)

    active_vgs_groups = re.finditer(
        regexes.PRTCONF_ACTIVE_VOLUME_GROUPS,
        volume_groups_information_body,
        flags=re.MULTILINE,
    )

    for active_vgs_group in active_vgs_groups:
        name, body = active_vgs_group.group('name', 'body')
        body_lines = body.splitlines()

        active_volume_group = unix.PrtconfActiveVgs(name=name)
        base_processors.save_raw_model(active_volume_group, evidence_file)
        db.save_relation(general_information_model, relations.Contains(), active_volume_group)

        for line in body_lines:
            line_elements = line.split()
            active_volume_group_kwargs = {
                kwarg: line_elements[index] for index, kwarg in mappings['active_volume_group'].items()
            }
            active_vg_info_model = unix.PrtconfActiveVgsInfo(**active_volume_group_kwargs)
            base_processors.save_raw_model(active_vg_info_model, evidence_file)
            db.save_relation(active_volume_group, relations.Contains(), active_vg_info_model)

    active_vgs_errors = re.finditer(
        regexes.PRTCONF_ACTIVE_VGS_ERROR_CATCH,
        volume_groups_information_body,
        flags=re.MULTILINE,
    )
    for active_vgs_error_catch in active_vgs_errors:
        error = active_vgs_error_catch.group('error_catch')
        active_vgs_error = unix.PrtconfActiveVgs(error=error)
        base_processors.save_raw_model(active_vgs_error, evidence_file)
        db.save_relation(general_information_model, relations.Contains(), active_vgs_error)


def psrinfo_processor(match, evidence_file):
    content = match['body']

    psrinfo_lines = content.splitlines()
    for line in psrinfo_lines:
        line = line.strip()

        raw_model = unix.Psrinfo(line=line)
        base_processors.save_raw_model(raw_model, evidence_file)


def virtinfo_processor(match, evidence_file, model, mapping):
    virtinfo_body = match['body']

    version_match = re.search(regexes.VIRTINFO_VERSION, virtinfo_body, flags=re.MULTILINE)
    version = version_match.group('version') if version_match else None

    domain_role_match = re.search(
        regexes.VIRTINFO_PARAMETERS.format(parameter='DOMAINROLE'),
        virtinfo_body,
        flags=re.MULTILINE,
    )
    domain_role = domain_role_match.group('data') if domain_role_match else None

    domain_name_match = re.search(
        regexes.VIRTINFO_PARAMETERS.format(parameter='DOMAINNAME'),
        virtinfo_body,
        flags=re.MULTILINE,
    )
    domain_name = domain_name_match.group('data').partition('=')[2] if domain_name_match else None

    domain_uuid_match = re.search(
        regexes.VIRTINFO_PARAMETERS.format(parameter='DOMAINUUID'),
        virtinfo_body,
        flags=re.MULTILINE,
    )
    domain_uuid = domain_uuid_match.group('data').partition('=')[2] if domain_uuid_match else None

    domain_control_match = re.search(
        regexes.VIRTINFO_PARAMETERS.format(parameter='DOMAINCONTROL'),
        virtinfo_body,
        flags=re.MULTILINE,
    )
    domain_control = domain_control_match.group('data').partition('=')[2] if domain_control_match else None

    domain_chassis_match = re.search(
        regexes.VIRTINFO_PARAMETERS.format(parameter='DOMAINCHASSIS'),
        virtinfo_body,
        flags=re.MULTILINE,
    )
    domain_chassis = domain_chassis_match.group('data').partition('=')[2] if domain_chassis_match else None

    virtinfo_raw_model = unix.Virtinfo(
        version=version,
        domain_name=domain_name,
        domain_uuid=domain_uuid,
        domain_control_name=domain_control,
        domain_chassis_serial_no=domain_chassis,
    )
    base_processors.save_raw_model(virtinfo_raw_model, evidence_file)

    if domain_role:
        domain_role_dict = dict(pair.partition('=')[::2] for pair in domain_role.split('|') if pair)
        kwargs = {value: domain_role_dict[key] for key, value in mapping.items()}
        domain_role_raw_model = model(**kwargs)
        base_processors.save_raw_model(domain_role_raw_model, evidence_file)
        db.save_relation(virtinfo_raw_model, relations.Contains(), domain_role_raw_model)


def zonename_processor(match, evidence_file):
    content = match['body']

    zonename = re.search(regexes.ZONENAME, content)
    if zonename:
        raw_model = unix.Zonename(zonename=zonename.groupdict()['zonename'])
        base_processors.save_raw_model(raw_model, evidence_file)


# TODO: add section inherit-pkg-dir when the data model has been updated.
def process_zonecfg(match, evidence_file, mappings):
    zonecfg_match = match['body']
    zonecfg_lines = zonecfg_match.split('\n')
    if len(zonecfg_lines) in [2, 3]:
        zonecfg_sections = re.finditer(regexes.ZONECFG_NO_OUTPUT_SECTION, zonecfg_match, flags=re.MULTILINE)
        for zonecfg_section in zonecfg_sections:
            general_raw_model = mappings['zonecfg']['model'](zonename=zonecfg_section.group('zonename'))
            base_processors.save_raw_model(general_raw_model, evidence_file)
    else:
        sections = [key for key in mappings if key != 'zonecfg']

        zonecfg_sections = re.finditer(regexes.ZONECFG_EACH_SECTION, zonecfg_match, flags=re.MULTILINE)

        for zonecfg_section in zonecfg_sections:
            zonename, body = zonecfg_section.group('zonename', 'body')
            zonecfg_general = re.search(regexes.ZONECFG_GENERAL, body, flags=re.MULTILINE)

            if zonecfg_general:
                zonecfg_general_str = clean_yaml_like(zonecfg_general['zonecfg_general'])

                kwargs = base_processors.read_yaml_like(
                    zonecfg_general_str,
                    mappings['zonecfg']['mapping'],
                    items_to_ignore=[
                        'file-mac-profile',  # TODO: check if this should be mapped
                        'global',  # TODO: check if this should be mapped
                    ],
                )
                if 'zonename' not in kwargs:
                    kwargs['zonename'] = zonename
                if 'fs_allowed' in kwargs:
                    kwargs['fs_allowed'] = kwargs['fs_allowed'].split(',')
                general_raw_model = mappings['zonecfg']['model'](**kwargs)
                base_processors.save_raw_model(general_raw_model, evidence_file)

                for section in sections:
                    process_zonecfg_section(section, body, general_raw_model, mappings, evidence_file)
            else:
                general_raw_model = mappings['zonecfg']['model'](zonename=zonename)
                base_processors.save_raw_model(general_raw_model, evidence_file)


def clean_yaml_like(value):
    return (
        value.replace(' not specified', ': not specified')
        .replace('"', '')
        .replace('[', '')
        .replace(']', '')
        .replace('(', '')
        .replace(')', '')
    )


def process_zonecfg_section(section_name, body, general_raw_model, mappings, evidence_file):
    """Extract and process individual zonecfg sections.

    Very loosely based on format explanation in:
    https://docs.oracle.com/cd/E36784_01/html/E36871/zonecfg-1m.html

    """
    zonecfg_sections = re.finditer(regexes.ZONECFG_SECTION.format(section=section_name), body, flags=re.MULTILINE)
    model_class = mappings[section_name]['model']
    list_fields = [
        field
        for field, field_type in model_class.model_public_fields().items()
        if list[str] in get_args(field_type.annotation)
    ]

    for zonecfg_section in zonecfg_sections:
        section = zonecfg_section.group('zonecfg_section')
        kwargs = base_processors.read_yaml_like(
            clean_yaml_like(section),
            mappings[section_name]['mapping'],
            items_to_ignore=section_name,
        )
        for list_field in list_fields:
            if list_field in kwargs:
                kwargs[list_field] = kwargs[list_field].split(',')
        raw_model = model_class(**kwargs)
        base_processors.save_raw_model(raw_model, evidence_file)
        db.save_relation(general_raw_model, relations.Contains(), raw_model)


def getconf_processor(match, evidence_file):
    raw_model = unix.Getconf(machine_model=match['machine_model'])
    base_processors.save_raw_model(raw_model, evidence_file)


def parstatus_processor(match, evidence_file, mappings):
    parstatus_content = match['content']

    cabinet_headers = {
        'cabinet_v1': r' +Cabinet +I/O +Bulk Power +Backplane\n +Blowers +Fans +Supplies +Power Boards\n +OK/ +OK/ +OK/ +OK/\nCab +Failed/ +Failed/ +Failed/ +Failed/\nNum +Cabinet Type +N Status +N Status +N Status +N Status +MP',
        'cabinet_v2': r' +Cabinet +I/O +Bulk Power +Backplane\n +Fans +Fans +Supplies +Power Boards\n +OK/ +OK/ +OK/ +OK/\nCab +Failed/ +Failed/ +Failed/ +FAILED/\nNum +Cabinet Type +N Status +N Status +N Status +N Status +GSP',
    }
    partition_headers = {
        'partition_v1': r'Par +# of +# of +I\/O\nNum +Status +Cells +Chassis +Core cell +Partition Name \(first 30 chars\)',
        'partition_v2': r'Par +State/ +Status\* +# of +# of +ILM/ +Partition Name\nNum +RunState +Blades +IOBays +SLM +\(first 15\n +\(GB\)\*\* +characters\)',
    }

    for subsection, headers in [
        ('Cabinet', cabinet_headers),
        ('Partition', partition_headers),
    ]:
        for variant, header in headers.items():
            subsection_match = re.search(
                regexes.PARSTATUS_TABLE_HEADER.format(header=header, subsection=subsection),
                parstatus_content,
                flags=re.MULTILINE,
            )
            if subsection_match:
                column_names = mappings[variant]['column_names']
                model_class = mappings[variant]['model']
                mapping = mappings[variant]['mapping']

                data = read_table_parstatus(
                    subsection_match.group('header'),
                    subsection_match.group('format').strip(),
                    subsection_match.group('body'),
                    column_names=column_names,
                )
                base_processors.save_data_to_model_with_mapping(data, evidence_file, model_class, mapping)

    for subsection, name in [
        ('Blade', 'blade'),
        ('Cell', 'cell'),
        ('Chassis', 'chassis'),
        ('Compute Enclosure', 'compute_enclosure'),
        ('IOBay', 'iobay'),
        ('Partition - HyperThread', 'partition_hyperthread'),
    ]:
        subsection_match = re.search(
            regexes.PARSTATUS_SUBSECTION_TABLE.format(subsection=re.escape(subsection)),
            parstatus_content,
            flags=re.MULTILINE,
        )
        if subsection_match:
            column_names = mappings[name]['column_names']
            model_class = mappings[name]['model']
            mapping = mappings[name]['mapping']

            data = read_table_parstatus(
                subsection_match.group('header'),
                subsection_match.group('format').strip(),
                subsection_match.group('body'),
                column_names=column_names,
            )
            base_processors.save_data_to_model_with_mapping(data, evidence_file, model_class, mapping)

    complex_information_match = re.search(
        regexes.PARSTATUS_SUBSECTION_LINES.format(subsection=re.escape('Complex')),
        parstatus_content,
        flags=re.MULTILINE,
    )

    if complex_information_match:
        complex_model = mappings['complex']['model']
        complex_mapping = mappings['complex']['mapping']
        complex_capacity_model = mappings['complex_capacity']['model']
        complex_capacity_mapping = mappings['complex_capacity']['mapping']

        complex_elements = {}
        complex_capacity_elements = {}

        complex_information_lines = complex_information_match.group('body').splitlines()
        for line in complex_information_lines:
            key, _, value = line.partition(':')
            if key.strip() in complex_mapping:
                complex_elements[key.strip()] = value.strip()
            if key.strip() in complex_capacity_mapping:
                complex_capacity_elements[key.strip()] = value.strip()

        complex_kwargs = {
            value: complex_elements[key] for key, value in complex_mapping.items() if key in complex_elements
        }
        complex_capacity_kwargs = {
            value: complex_capacity_elements[key]
            for key, value in complex_capacity_mapping.items()
            if key in complex_capacity_elements
        }

        complex_raw_model = complex_model(**complex_kwargs)
        base_processors.save_raw_model(complex_raw_model, evidence_file)

        complex_capacity_raw_model = complex_capacity_model(**complex_capacity_kwargs)
        base_processors.save_raw_model(complex_capacity_raw_model, evidence_file)

        db.save_relation(complex_raw_model, relations.Contains(), complex_capacity_raw_model)


def zoneadm_processor(match, evidence_file, model, mappings):
    zoneadm_body = match['body']
    zoneadm_data = [line.split(':') for line in zoneadm_body.splitlines()]

    for data in zoneadm_data:
        if len(data) == 7:
            mapping = mappings['SunOS 5.10']
        elif len(data) == 8:
            mapping = mappings['SunOS 5.11_v2']
        elif len(data) in [9, 10, 11]:
            mapping = mappings['SunOS 5.11']
        else:
            raise exceptions.ProcessingError(f'Unexpected data length: {len(data)}. Data: {data}.')

        base_processors.save_line_to_model_with_mapping(data, evidence_file, model, mapping)


def pooladm_processor(match, evidence_file, mappings):
    pooladm_system_default = match['system_default']
    pooladm_body = match['pooladm_body']

    # Process pooladm 'system default' group (general)

    system_default_kwargs = base_processors.read_key_space_value(pooladm_system_default, mappings['pooladm_general'])
    system_default_raw_model = unix.Pooladm(**system_default_kwargs)
    base_processors.save_raw_model(system_default_raw_model, evidence_file)

    with db.create_batch() as batch_db:
        # Process pooladm 'pool' groups
        pool_groups = re.finditer(regexes.POOLADM_POOL, pooladm_body, flags=re.MULTILINE)
        for pool_group in pool_groups:
            pool = pool_group.group('pool')
            pool_kwargs = base_processors.read_key_space_value(pool, mappings['pools'])
            pool_raw_model = unix.PooladmPools(**pool_kwargs)
            base_processors.save_raw_model(pool_raw_model, evidence_file, batch_db)
            batch_db.save_relation(system_default_raw_model, relations.Contains(), pool_raw_model)

        # Process pooladm 'pset' groups
        pset_groups = re.finditer(regexes.POOLADM_PSET, pooladm_body, flags=re.MULTILINE)
        for pset_group in pset_groups:
            pset, cpus = pset_group.group('pset', 'cpus')
            pset_kwargs = base_processors.read_key_space_value(pset, mappings['psets'])
            pset_raw_model = unix.PooladmPsets(**pset_kwargs)
            base_processors.save_raw_model(pset_raw_model, evidence_file, batch_db)
            batch_db.save_relation(system_default_raw_model, relations.Contains(), pset_raw_model)

            # Process pooladm 'cpu' groups for each pset group
            cpu_groups = re.finditer(regexes.POOLADM_CPU, cpus, flags=re.MULTILINE)
            for cpu_group in cpu_groups:
                cpu = cpu_group.group('cpu')
                cpu_kwargs = base_processors.read_key_space_value(cpu, mappings['cpus'])
                cpu_raw_model = unix.PooladmCpus(**cpu_kwargs)
                base_processors.save_raw_model(cpu_raw_model, evidence_file, batch_db)
                batch_db.save_relation(pset_raw_model, relations.Contains(), cpu_raw_model)


def ldm_list_processor(match, evidence_file, model, mapping):
    mapping_count = len(mapping)

    if mapping_count not in [8, 9]:
        raise exceptions.MappingKeyNotFoundError('Unable to parse data, unknown mapping.')

    ldm_list_header = match['header'].split()
    ldm_list_body = match['body']

    if mapping_count != len(ldm_list_header):
        raise exceptions.MappingKeyNotFoundError('Different number of headers compared to mapping.')

    lines = ldm_list_body.splitlines()
    for line in lines:
        line_items = line.split()
        if line_items[1] == 'active':
            line_items = [*line_items[: mapping_count - 1], ' '.join(line_items[mapping_count - 1 :])]

            kwargs = {mapping[header]: item or None for header, item in zip(ldm_list_header, line_items, strict=True)}
        elif line_items[1] == 'bound':
            kwargs = {
                'name': line_items[0],
                'state': line_items[1],
                'flags': line_items[2],
                'cons': line_items[3],
                'vcpu': line_items[4],
                'memory': line_items[5],
                # No UTIL/NORM/UPTIME
            }
        elif line_items[1] == 'inactive' and len(line_items) == 4:
            kwargs = {
                'name': line_items[0],
                'state': line_items[1],
                'flags': line_items[2],
                # No CONS
                'vcpu': line_items[3],
                # No MEMORY
                # No UTIL/NORM/UPTIME
            }
        elif line_items[1] == 'inactive' and len(line_items) == 5:
            kwargs = {
                'name': line_items[0],
                'state': line_items[1],
                'flags': line_items[2],
                # No CONS
                'vcpu': line_items[3],
                'memory': line_items[4],
                # No UTIL/NORM/UPTIME
            }
        else:
            kwargs = {
                'name': line_items[0],
                'state': line_items[1],
                'flags': line_items[2],
                # No CONS
                'vcpu': line_items[3],
                'memory': line_items[4],
                # No UTIL/NORM/UPTIME
            }

        ldm_list_raw_model = unix.LdmList(**kwargs)
        base_processors.save_raw_model(ldm_list_raw_model, evidence_file)


def ldm_v_processor(match, evidence_file, model):
    ldm_v_body = match['body']

    ldom_manager_match = re.search(regexes.LDOM_MANAGER, ldm_v_body, flags=re.MULTILINE)
    ldom_manager_version = ldom_manager_match.group('ldom_manager_version') if ldom_manager_match else None
    hypervisor_version = ldom_manager_match.group('hypervisor_version') if ldom_manager_match else None
    hypervisor_md_version = ldom_manager_match.group('hypervisor_md_version') if ldom_manager_match else None

    system_prom_match = re.search(regexes.SYSTEM_PROM, ldm_v_body, flags=re.MULTILINE)
    lines = system_prom_match.group('body').splitlines()
    kwargs = {}
    for line in lines:
        hostconfig_match = re.search(regexes.SYSTEM_PROM_MATCH.format(section=re.escape('Hostconfig')), line)
        if hostconfig_match:
            kwargs['system_prom_hostconfig'] = hostconfig_match.group('match')
            continue

        hypervisor_match = re.search(regexes.SYSTEM_PROM_MATCH.format(section=re.escape('Hypervisor')), line)
        if hypervisor_match:
            kwargs['system_prom_hypervisor'] = hypervisor_match.group('match')
            continue

        openboot_match = re.search(regexes.SYSTEM_PROM_MATCH.format(section=re.escape('OpenBoot')), line)
        if openboot_match:
            kwargs['system_prom_openboot'] = openboot_match.group('match')
            continue

        post_match = re.search(regexes.SYSTEM_PROM_MATCH.format(section=re.escape('Post')), line)
        if post_match:
            kwargs['system_prom_post'] = post_match.group('match')
            continue

    ldm_v_raw_model = model(
        logical_domains_manager_version=ldom_manager_version,
        hypervisor_control_protocol_version=hypervisor_version,
        using_hypervisor_md_version=hypervisor_md_version,
        **kwargs,
    )
    base_processors.save_raw_model(ldm_v_raw_model, evidence_file)


def ldm_list_resmgmt_info(match, evidence_file):
    ldm_list_resmgmt_match = match['body']
    ldm_list_resmgmt_groups = re.finditer(regexes.LDM_LIST_RESMGMT_EACH, ldm_list_resmgmt_match, flags=re.MULTILINE)

    for ldm_list_resmgmt_group in ldm_list_resmgmt_groups:
        name_2, core, constraint = ldm_list_resmgmt_group.group('name_2', 'core', 'constraint')
        ldm_list_o_resmgmt_model = unix.LdmListOResgmt(
            name=name_2,
        )
        base_processors.save_raw_model(ldm_list_o_resmgmt_model, evidence_file)

        ldm_list_cores = re.finditer(regexes.LDM_LIST_RESMGMT_CORES, core, flags=re.MULTILINE)
        for group in ldm_list_cores:
            # TODO: implement count in the core_model once this attribute has been introduced
            if group['cid_cpuset']:
                cid_cpuset_lines = group['cid_cpuset'].splitlines()
                for line in cid_cpuset_lines:
                    cid, _, cpuset = line.partition(' (')
                    cid = cid.strip()
                    cpuset = cpuset.replace(')', '').strip()

                    ldm_list_o_resmgmt_core_model = unix.LdmListOResgmtCore(
                        cid=cid,
                        cpuset=cpuset,
                    )
                    base_processors.save_raw_model(ldm_list_o_resmgmt_core_model, evidence_file)
                    db.save_relation(ldm_list_o_resmgmt_model, relations.Contains(), ldm_list_o_resmgmt_core_model)

        kwargs = {}
        constraint_lines = constraint.splitlines()
        for line in constraint_lines:
            cpu_match = re.search(regexes.RESMGMT_CONSTRAINT_MATCH.format(section=re.escape('cpu')), line)
            if cpu_match:
                kwargs['cpu'] = cpu_match.group('match')

            max_cores_match = re.search(regexes.RESMGMT_CONSTRAINT_MATCH.format(section=re.escape('max-cores')), line)
            if max_cores_match:
                kwargs['max_cores'] = max_cores_match.group('match')

            physical_bindings_match = re.search(
                regexes.RESMGMT_CONSTRAINT_MATCH.format(section=re.escape('physical-bindings')),
                line,
            )
            if physical_bindings_match:
                kwargs['physical_bindings'] = physical_bindings_match.group('match')
            # TODO: implement 'threading'

        ldm_list_o_resmgmt_constraint_model = unix.LdmListOResgmtConstraint(**kwargs)
        base_processors.save_raw_model(ldm_list_o_resmgmt_constraint_model, evidence_file)
        db.save_relation(ldm_list_o_resmgmt_model, relations.Contains(), ldm_list_o_resmgmt_constraint_model)


def win32_operating_system_processor(match, evidence_file, model, mapping):
    base_processors.save_line_to_model_with_mapping(match, evidence_file, model, mapping)


def win32_network_adapter_configuration(match, evidence_file):
    win32_network_adapter_configuration = {}

    dns_domain_match = match['dns_domain'] or None
    ip_address_match = match['ip_addresses']

    if dns_domain_match:
        _, _, dns_domain = dns_domain_match.partition(': ')
        win32_network_adapter_configuration['dns_domain'] = dns_domain.strip()

    ip_addresses = []

    for line in ip_address_match.splitlines():
        if line:
            _, _, ip_address = line.partition(': ')
            ip_addresses.append(ip_address.strip())

    win32_network_adapter_configuration['ip_address'] = ip_addresses

    # Saving Win32NetworkAdapterConfiguration model in ArangoDB
    win32_network_adapter_configuration_raw_model = windows.Win32NetworkAdapterConfiguration(
        **win32_network_adapter_configuration,
    )
    base_processors.save_raw_model(win32_network_adapter_configuration_raw_model, evidence_file)


def win32_computer_system(match, evidence_file, model, mapping):
    win32_computer_system = {}
    for line in match['body'].splitlines():
        key, _, value = line.partition(': ')
        win32_computer_system[key.strip()] = value

    # Saving Win32ComputerSystem model in ArangoDB
    base_processors.save_line_to_model_with_mapping(win32_computer_system, evidence_file, model, mapping)


def win32_processor(match, evidence_file, model, mapping):
    win32_processor_groups = re.finditer(regexes.WINDOWS_PROCESSOR_GROUPS, match['content'], flags=re.MULTILINE)

    for processor_group in win32_processor_groups:
        kwargs = {field: processor_group[key] for key, field in mapping.items()}
        win32_processor_raw_model = model(**kwargs)
        base_processors.save_raw_model(win32_processor_raw_model, evidence_file)


def read_table_parstatus(header, column_format, body, column_names=None, delimiter=' '):
    """Convert a fixed format table to a DataFrame using base_processors.read_table.

    In this table we encountered cases when there were a different amount of delimiter
    characters between the columns in the table, so we need to fix the format to work correctly.

    In case of multiple subsequent delimiter characters all except the last are replaced
    by '=', to make the format compatible with the read_table function.

    """
    column_format = re.sub(rf'{delimiter}(?={delimiter})', len(delimiter) * '=', column_format)
    return base_processors.read_table(header, column_format, body, column_names, delimiter)


def icod_stat(match, evidence_file, model, mappings):
    icod_stat_match = match['body']
    if 'ERROR:   iCOD is not supported on this class of system.' in icod_stat_match:
        return None

    icod_stat_sections = re.finditer(regexes.ICOD_STAT_GENERIC_EACH, icod_stat_match, flags=re.MULTILINE)

    kwargs = {}
    for icod_stat_section in icod_stat_sections:
        icod_stat_each = icod_stat_section.group('icod_stat_each')
        icod_stat_lines = icod_stat_each.splitlines()

        icod_stat_elements = {}
        for line in icod_stat_lines:
            key, _, value = line.partition(':')
            key = key.strip()
            icod_stat_elements[key] = value.strip()

            if key not in mappings['generic_section']:
                raise exceptions.MappingKeyNotFoundError(
                    f'The key: {key} is not found in the mapping for {evidence_file}',
                )

        kwargs = {
            value: icod_stat_elements[key]
            for key, value in mappings['generic_section'].items()
            if key in icod_stat_elements
        }

    local_hard_partitioning_kwargs = {}
    local_hard_partitioning = re.search(
        regexes.ICOD_STAT_SUBSECTIONS.format(subsection='Local Hard Partition Information'),
        icod_stat_match,
        flags=re.MULTILINE,
    )
    if local_hard_partitioning:
        local_hard_partitioning_elements = {}

        local_hard_partitioning_lines = local_hard_partitioning.group('body').strip('\n').splitlines()
        for line in local_hard_partitioning_lines:
            if not set(line).difference('-'):
                # ignore the '-----' line
                continue

            key, _, value = line.partition(':')
            key = key.strip()
            local_hard_partitioning_elements[key] = value.strip()

            if key not in mappings['local_hard_partitioning']:
                raise exceptions.MappingKeyNotFoundError(
                    f'The key: {key} is not found in the mapping for {evidence_file}',
                )

        local_hard_partitioning_kwargs = {
            value: local_hard_partitioning_elements[key]
            for key, value in mappings['local_hard_partitioning'].items()
            if key in local_hard_partitioning_elements
        }

    global_icod_information_kwargs = {}
    global_icod_information = re.search(
        regexes.ICOD_STAT_SUBSECTIONS.format(subsection='Global iCOD Information'),
        icod_stat_match,
        flags=re.MULTILINE,
    )
    if global_icod_information:
        global_icod_information_elements = {}

        global_icod_information_lines = global_icod_information.group('body').strip('\n').splitlines()
        for line in global_icod_information_lines:
            if not set(line).difference('-'):
                # ignore the '-----' line
                continue
            if line.startswith('+'):
                # ignore lines starting with "+", which are not relevant for the data model
                continue

            key, _, value = line.partition(':')
            key = key.strip()
            global_icod_information_elements[key] = value.strip()

            if key not in mappings['global_icod_information']:
                raise exceptions.MappingKeyNotFoundError(
                    f'The key: {key} is not found in the mapping for {evidence_file}',
                )

        global_icod_information_kwargs = {
            value: global_icod_information_elements[key]
            for key, value in mappings['global_icod_information'].items()
            if key in global_icod_information_elements
        }

    # Change request to be made to include instance capacity enabled: True/False (boolean)
    # for loading last row: 'machine is not an Instant Capacity System'

    icod_stat_model = model(
        **kwargs,
        **local_hard_partitioning_kwargs,
        **global_icod_information_kwargs,
    )
    base_processors.save_raw_model(icod_stat_model, evidence_file)


def ldm_list_devices_p_cpu_processor(match, evidence_file):
    version_model = unix.LdmListDevicesPCpu(version=match['version'])
    base_processors.save_raw_model(version_model, evidence_file)

    if match['vcpu']:
        vcpu_match = match['vcpu']
        vcpu_lines = vcpu_match.splitlines()
        for line in vcpu_lines:
            line_items = line.split('|')
            free_vcpus_model = unix.LdmListDevicesPCpuVcpu(
                pid=line_items[1].partition('=')[2],
                free=line_items[2].partition('=')[2],
            )
            base_processors.save_raw_model(free_vcpus_model, evidence_file)

            db.save_relation(version_model, relations.Contains(), free_vcpus_model)


def ioscan_processor(match, evidence_file, model, mapping):
    ioscan_information = re.search(regexes.IOSCAN_TABLE, match['body'], flags=re.MULTILINE)

    if not ioscan_information:
        raise exceptions.SectionNotFoundError('No match found for the IOSCAN_TABLE subregexes.')

    ioscan_header = ioscan_information.group('header')
    header_items_to_replace_mapping = {
        'H/W Path': 'H/W_Path',
        'S/W State': 'S/W_State',
        'H/W Type': 'H/W_Type',
    }
    for key, value in header_items_to_replace_mapping.items():
        ioscan_header = ioscan_header.replace(key, value)

    header_items = ioscan_header.split()
    ioscan_body_lines = ioscan_information.group('body').strip('\n').splitlines()
    for line in ioscan_body_lines:
        line_items = line.split()
        if len(line_items) != len(header_items):
            raise exceptions.ProcessingError(
                f'Header length {len(header_items)} does not match length of body item {len(line_items)}.',
            )

        kwargs = {mapping[header_item]: line_items[index] for index, header_item in enumerate(header_items)}

        ioscan_model = model(**kwargs)
        base_processors.save_raw_model(ioscan_model, evidence_file)


def machinfo_processor(match, evidence_file):
    machinfo_content = match['body']
    machinfo = {}

    os_info_body = re.search(regexes.MACHINFO_OS_INFO, machinfo_content, flags=re.MULTILINE)
    if os_info_body:
        for line in os_info_body.group('os_info').splitlines():
            if '=' in line:
                os_key, _, os_value = line.partition('=')
            elif ':' in line:
                os_key, _, os_value = line.partition(':')
            os_key = os_key.lower().strip().replace(' ', '')

            if os_key in ['sysname', 'nodename', 'release', 'version', 'machine', 'idnumber', 'vmunix_release_version']:
                machinfo['os_info_' + os_key] = os_value.strip()

    revision = re.search(regexes.MACHINFO_REVISION, machinfo_content, flags=re.MULTILINE)
    if revision:
        machinfo['revision'] = revision.group('revision')

    platform_info_match = re.search(regexes.MACHINFO_PLATFORM_INFO, machinfo_content, flags=re.MULTILINE)
    if platform_info_match:
        machinfo['platform_info_model'] = platform_info_match.group('model').replace('"', '')
        machinfo['platform_info_machine_id_number'] = platform_info_match.group('machine_id_number')
        machinfo['platform_info_machine_serial_number'] = platform_info_match.group('machine_serial_number')

    firmware_info_match = re.search(regexes.MACHINFO_FIRMWARE_INFO, machinfo_content, flags=re.MULTILINE)
    if firmware_info_match:
        machinfo['firmware_info_firmware_revision'] = firmware_info_match.group('firmware_revision')
        machinfo['firmware_info_fp_swa_driver_revision'] = firmware_info_match.group('driver_revision')
        machinfo['firmware_info_ipmi_supported'] = firmware_info_match.group('ipmi')
        machinfo['firmware_info_bmc_firmware_revision'] = firmware_info_match.group('bmv_revision')

    machinfo_raw_model = unix.Machinfo(**machinfo)
    base_processors.save_raw_model(machinfo_raw_model, evidence_file)

    memory_match = re.search(regexes.MACHINFO_MEMORY, machinfo_content, flags=re.MULTILINE)
    if memory_match:
        memory_raw_model = unix.MachinfoMemory(**memory_match.groupdict())
        base_processors.save_raw_model(memory_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), memory_raw_model)

    cpu_info_v1_match = re.search(regexes.MACHINFO_CPU_INFO_V1, machinfo_content, flags=re.MULTILINE)
    cpu_info_v2_match = re.search(regexes.MACHINFO_CPU_INFO_V2, machinfo_content, flags=re.MULTILINE)
    cpu_info_v3_match = re.search(regexes.MACHINFO_CPU_INFO_V3, machinfo_content, flags=re.MULTILINE)
    cpu_info_v4_match = re.search(regexes.MACHINFO_CPU_INFO_V4, machinfo_content, flags=re.MULTILINE)
    cpu_info_v5_match = re.search(regexes.MACHINFO_CPU_INFO_V5, machinfo_content, flags=re.MULTILINE)
    if cpu_info_v1_match:
        cpu_info_dict = {
            'cpu': cpu_info_v1_match.group('cpu'),
            'cores': cpu_info_v1_match.group('cores'),
            'logical_processors': cpu_info_v1_match.group('logical_processors'),
            'qpi_in_gt_per_s': (cpu_info_v1_match.group('qpi_gt_per_s') or None),
            'bus_in_mt_per_s': (cpu_info_v1_match.group('bus_mt_per_s') or None),
            'bus_mhz': cpu_info_v1_match.group('bus_mhz') or None,
            'cpu_version': cpu_info_v1_match.group('cpu_version'),
            'active_processor_sockets_count': cpu_info_v1_match.group('active_processor_socket_count'),
            'active_processor_cores_count': cpu_info_v1_match.group('active_processor_core_count'),
            'active_processor_cores_range': (cpu_info_v1_match.group('active_processor_cores_range') or None),
            'active_processor_logical_processor_count': (
                cpu_info_v1_match.group('active_processor_logical_count') or None
            ),
            'active_processor_logical_processor_range': (
                cpu_info_v1_match.group('active_processor_logical_range') or None
            ),
            'active_processor_lcpu_attribute': (cpu_info_v1_match.group('active_processor_lcpu') or None),
        }
        cpu_raw_model = unix.MachinfoCpu(**cpu_info_dict)
        base_processors.save_raw_model(cpu_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cpu_raw_model)
    elif cpu_info_v2_match:
        cpu_info_dict = {}
        for line in cpu_info_v2_match.group('cpu_group').splitlines():
            if '=' in line:
                cpu_key, _, cpu_value = line.partition('=')
            elif ':' in line:
                cpu_key, _, cpu_value = line.partition(':')
            else:
                if 'Exclusive Bus Cache Line Replacement' in line:
                    cpu_info_dict['exclusive_bus_cache_line_replacement'] = line.split()[-1].lower()
                    continue
                else:
                    continue
            cpu_key = cpu_key.lower().strip().replace(' ', '').replace('-', '')

            if cpu_key in [
                'numberofcpus',
                'numberofenabledcpus',
                'numberofenabledsockets',
                'corespersocket',
                'clockspeed',
                'busspeed',
                'vendorinformation',
                'processorserialnumber',
                'processorversioninfo',
                'architecturerevision',
                'processorfamily',
                'processormodel',
                'implemented',
                'selected',
                'processorrevision',
                'largestcpuidreg',
                'processorcapabilities',
                'implementslongbranch',
                'implements16byteatomicoperations',
            ]:
                cpu_info_dict[f'cpu_info_{cpu_key}'] = cpu_value.strip().replace('"', '')
        cpu_raw_model = unix.MachinfoCpu(**cpu_info_dict)
        base_processors.save_raw_model(cpu_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cpu_raw_model)
    elif cpu_info_v3_match:
        cpu_info_dict = {
            'cpu': cpu_info_v3_match.group('cpu'),
            'logical_processors': cpu_info_v3_match.group('logical_processors'),
            'logical_processors_range': cpu_info_v3_match.group('logical_processors_range'),
            'bus_in_mt_per_s': cpu_info_v3_match.group('bus_mt_per_s'),
            'cpu_version': cpu_info_v3_match.group('cpu_version'),
        }
        cpu_raw_model = unix.MachinfoCpu(**cpu_info_dict)
        base_processors.save_raw_model(cpu_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cpu_raw_model)
    elif cpu_info_v4_match:
        cpu_info_dict = {
            'cpu': cpu_info_v4_match.group('cpu'),
            'logical_processors': cpu_info_v4_match.group('logical_processors') or None,
            'logical_processors_range': cpu_info_v4_match.group('logical_processors_range') or None,
            'qpi_in_gt_per_s': cpu_info_v4_match.group('qpi_gt_per_s'),
            'cpu_version': cpu_info_v4_match.group('cpu_version'),
        }
        cpu_raw_model = unix.MachinfoCpu(**cpu_info_dict)
        base_processors.save_raw_model(cpu_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cpu_raw_model)
    elif cpu_info_v5_match:
        cpu_info_dict = {
            'cpu': cpu_info_v5_match.group('cpu'),
            'bus_mhz': cpu_info_v5_match.group('bus_mhz'),
            'cpu_version': cpu_info_v5_match.group('cpu_version'),
        }
        cpu_raw_model = unix.MachinfoCpu(**cpu_info_dict)
        base_processors.save_raw_model(cpu_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cpu_raw_model)
    else:
        raise exceptions.SectionNotFoundError('No match found for the machinfo cpu subsection.')

    cache_info_match = re.search(regexes.MACHINFO_CACHE_INFO, machinfo_content, flags=re.MULTILINE)
    if cache_info_match:
        group_model_mapping = {
            'l1_instruction': unix.MachinfoCacheInfoL1Instruction,
            'l1_data': unix.MachinfoCacheInfoL1Data,
            'l2_instruction': unix.MachinfoCacheInfoL2Instruction,
            'l2_data': unix.MachinfoCacheInfoL2Data,
            'l2_unified': unix.MachinfoCacheInfoL2Unified,
            'l3_unified': unix.MachinfoCacheInfoL3Unified,
        }
        for key, value in group_model_mapping.items():
            machinfo_cache_processor(cache_info_match, key, value, machinfo_raw_model, evidence_file)


def machinfo_cache_processor(cache_info_match, group_name, model, machinfo_raw_model, evidence_file):
    cache_info_section_match = cache_info_match.group(group_name)
    if cache_info_section_match:
        size_group, _, associativity_group = cache_info_section_match.partition(', ')
        size_value = size_group.partition(' = ')[2]
        associativity_value = associativity_group.partition(' = ')[2]
        cache_object_dict = {
            'size': size_value.strip(),
            'associativity': associativity_value.strip(),
        }
        cache_raw_model = model(**cache_object_dict)
        base_processors.save_raw_model(cache_raw_model, evidence_file)
        db.save_relation(machinfo_raw_model, relations.Contains(), cache_raw_model)


def process_aix_errpt(match, evidence_file, model):
    errpt_content = match['body']
    errpt_groups = re.finditer(regexes.ERRPT_PMIG_EACH, errpt_content, flags=re.MULTILINE)

    for errpt_group in errpt_groups:
        errpt_model = model(**errpt_group.groupdict())
        base_processors.save_raw_model(errpt_model, evidence_file)


def ovs_agent_log_processor(match, evidence_file, model):
    ovs_agent_log_match = match['content']
    ovs_agent_log_lines = ovs_agent_log_match.splitlines()
    for line in ovs_agent_log_lines:
        # Ignoring error tracebacks raised in the output between debug lines
        if line.startswith('['):
            raw_model = model(line=line.strip())
            base_processors.save_raw_model(raw_model, evidence_file)


def ovs_agent_db_server_pool_processor(match, evidence_file, model, mapping):
    server_pool_dict = {}
    for key, value in mapping.items():
        if value == 'pool_member_ip_list':
            lines = match[key].splitlines()
            if len(lines) == 1:
                ip_items = lines[0].split(', ')
                server_pool_dict[value] = [item.replace("'", '') for item in ip_items]
            else:
                server_pool_dict[value] = [line.lstrip().rstrip(',').replace("'", '') for line in lines]
        else:
            server_pool_dict[value] = match[key]
    ovs_agent_db_server_pool_model = model(**server_pool_dict)
    base_processors.save_raw_model(ovs_agent_db_server_pool_model, evidence_file)


def ovs_agent_db_server_pool_servers_processor(match, evidence_file, model):
    server_pool_servers_content = match['body']
    server_pool_servers_groups = re.finditer(
        regexes.SERVER_POOL_SERVERS_EACH,
        server_pool_servers_content,
        flags=re.MULTILINE,
    )

    for server_pool_servers_group in server_pool_servers_groups:
        data = server_pool_servers_group.groupdict()
        data['roles'] = [role for role in data['roles'].replace("'", '').split(', ')]
        server_pool_servers_model = model(
            **data,
        )
        base_processors.save_raw_model(server_pool_servers_model, evidence_file)


def extract_line_information_matched_to_header_without_formatline(header, body, splitting_character='~'):
    # padding the body with splitting_character to act as delimiter
    body_list = []
    for count, value in enumerate(header):
        if value != ' ' and count < len(body):
            body_list.append(body[count])
        elif value == ' ' and header[count + 1] == ' ':
            body_list.append(body[count])
        else:
            body_list.append(splitting_character)

    body_list = ''.join(body_list).split(splitting_character)
    body_items = [item.strip() for item in body_list if item]
    header_items = header.split()

    return header_items, body_items


def process_oakcli_show_processor(match, evidence_file, model, mapping):
    oakcli_show_processor_information = re.search(regexes.OAKCLI_SHOW_PROCESSOR, match['body'], flags=re.MULTILINE)

    if oakcli_show_processor_information:
        if '~' in oakcli_show_processor_information['body']:
            raise exceptions.ProcessingError('~ character natively found in the contents.')

        oakcli_show_processor_header = oakcli_show_processor_information['header'].strip()
        oakcli_show_processor_lines = oakcli_show_processor_information['body'].splitlines()
        with db.create_batch() as batch_db:
            for line in oakcli_show_processor_lines:
                line = line.strip()

                header_items, body_items = extract_line_information_matched_to_header_without_formatline(
                    oakcli_show_processor_header,
                    line,
                )

                if len(body_items) != len(header_items):
                    raise exceptions.ProcessingError('Amount of items in body does not match header.')

                data = {mapping[header]: body for header, body in zip(header_items, body_items, strict=True)}
                oakcli_show_processor_model = model(**data)
                base_processors.save_raw_model(oakcli_show_processor_model, evidence_file, db_handler=batch_db)


def process_oakcli_show_core_config_key(match, evidence_file):
    raise exceptions.ProcessingError(
        'This scenario has not been encountered and thus not implemented yet. Inform the HW team to implement this.',
    )


def process_oakcli_show_cpupool(match, evidence_file, node_id):
    oakcli_show_cpupool_body = match['body']
    oakcli_show_cpupools = re.finditer(regexes.OAKCLI_SHOW_CPUPOOL_EACH, oakcli_show_cpupool_body, flags=re.MULTILINE)

    with db.create_batch() as batch_db:
        for oakcli_show_cpupool in oakcli_show_cpupools:
            data = oakcli_show_cpupool.groupdict()
            data['node_id'] = node_id
            if len(data['cpu_list'].splitlines()) > 1:
                data['cpu_list'] = ''.join(
                    [
                        line.strip() if not line.strip().endswith(',') else line.strip() + ' '
                        for line in data['cpu_list'].splitlines()
                    ],
                )
            data['cpu_list'] = [item for item in data['cpu_list'].split(', ')]

            oakcli_show_cpupool_model = unix.OakcliShowCpupool(
                **data,
            )
            base_processors.save_raw_model(oakcli_show_cpupool_model, evidence_file, db_handler=batch_db)


def process_oda_implementation_type(match, evidence_file):
    implementation_type_body = match['body'].strip()
    implementation_type_model = unix.OakcliValidate(implementation_type=implementation_type_body)
    base_processors.save_raw_model(implementation_type_model, evidence_file)


def hpvmstatus_v_processor(match, evidence_file, model, mapping):
    hpvmstatus_match = match['body']
    hpvmstatus_sections = re.finditer(regexes.HPVMSTATUS_V_SECTION_EACH, hpvmstatus_match, flags=re.MULTILINE)

    if not hpvmstatus_sections:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    for hpvmstatus_section in hpvmstatus_sections:
        hpvmstatus_each = hpvmstatus_section.group('hpvmstatus_each')
        hpvmstatus_section_lines = hpvmstatus_each.splitlines()

        kwargs = hpvmstatus_line_processing(hpvmstatus_section_lines, mapping, evidence_file)

        hpvmstatus_model = model(**kwargs)
        base_processors.save_raw_model(hpvmstatus_model, evidence_file)


def hpvmstatus_line_processing(lines, mapping, evidence_file):
    elements = {}
    for line in lines:
        key, _, value = line.partition(':')
        key = key.strip()
        elements[key] = value.strip()

        if key not in mapping:
            raise exceptions.MappingKeyNotFoundError(f'The key: {key} is not found in the mapping for {evidence_file}')

        subsection_kwargs = {value: elements[key] for key, value in mapping.items() if key in elements}

    return subsection_kwargs


def hpvmstatus_kwargs(section, subsection, mapping, evidence_file):
    subsection_details = re.search(
        regexes.HPVMSTATUS_V_P_SUBSECTIONS.format(subsection=subsection),
        section,
        flags=re.MULTILINE,
    )
    if subsection_details:
        subsection_lines = subsection_details.group('body').strip('\n').splitlines()

        return hpvmstatus_line_processing(subsection_lines, mapping, evidence_file)
    else:
        return {}


def hpvmstatus_fetch_data_save_relation_and_model(section, subsection, mapping, model, hpvmstatus_model, evidence_file):
    subsection_details = re.search(
        regexes.HPVMSTATUS_V_P_SUBSECTIONS.format(subsection=subsection),
        section,
        flags=re.MULTILINE,
    )
    if subsection_details:
        body = subsection_details.group('body')
        v_p_subsubsections = re.finditer(regexes.HPVMSTATUS_V_P_SUBSUBSECTIONS, body, flags=re.MULTILINE)

        for v_p_subsubsection in v_p_subsubsections:
            subsubsection = v_p_subsubsection.group('subsubsection')
            lines = subsubsection.splitlines()

            kwargs = hpvmstatus_line_processing(lines, mapping, evidence_file)

            model_to_store = model(**kwargs)
            base_processors.save_raw_model(model_to_store, evidence_file)

            db.save_relation(hpvmstatus_model, relations.Contains(), model_to_store)


def hpvmstatus_v_p_processor(match, evidence_file, model, mappings):
    hpvmstatus_match = match['content']
    hpvmstatus_sections = re.finditer(regexes.HPVMSTATUS_V_P_SECTION_EACH, hpvmstatus_match, flags=re.MULTILINE)

    if not hpvmstatus_sections:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    for hpvmstatus_section in hpvmstatus_sections:
        hpvmstatus_each, machine_name = hpvmstatus_section.group('hpvmstatus_each', 'machine_name')
        virtual_machine_details = re.search(
            regexes.HPVMSTATUS_V_P_SUBSECTIONS.format(subsection='Virtual Machine Details'),
            hpvmstatus_each,
            flags=re.MULTILINE,
        )
        if virtual_machine_details:
            virtual_machine_details_lines = virtual_machine_details.group('body').strip('\n').splitlines()
            virtual_machine_kwargs = hpvmstatus_line_processing(
                virtual_machine_details_lines,
                mappings['virtual_machine_details'],
                evidence_file,
            )

            if machine_name != virtual_machine_kwargs['virtual_machine_name']:
                raise exceptions.ProcessingError(
                    f'The machine name in the script command "{machine_name}" is not equal to the machine name found inside the section "{virtual_machine_kwargs["virtual_machine_name"]}"',
                )

        online_migration_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Online Migration Details',
            mappings['online_migration_details'],
            evidence_file,
        )
        suspend_resume_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Suspend/Resume Details',
            mappings['suspend_resume_details'],
            evidence_file,
        )
        boot_time_information_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Boot-time Information',
            mappings['boot_time_information'],
            evidence_file,
        )
        authorized_administrators_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Authorized Administrators',
            mappings['authorized_administrators'],
            evidence_file,
        )
        virtual_cpu_details_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Virtual CPU Details',
            mappings['virtual_cpu_details'],
            evidence_file,
        )
        memory_details_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Memory Details',
            mappings['memory_details'],
            evidence_file,
        )
        dynamic_memory_information_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Dynamic Memory Information',
            mappings['dynamic_memory_information'],
            evidence_file,
        )
        misc_interface_details_kwargs = hpvmstatus_kwargs(
            hpvmstatus_each,
            'Misc Interface Details',
            mappings['misc_interface_details'],
            evidence_file,
        )
        remote_console_information = re.search(
            regexes.HPVMSTATUS_V_P_REMOTE_CONSOLE_INFO,
            hpvmstatus_each,
            flags=re.MULTILINE,
        )
        remote_console_kwargs = {}
        if remote_console_information:
            remote_console_kwargs['remote_console'] = remote_console_information['remote_console']

        hpvmstatus_model = model(
            **virtual_machine_kwargs,
            **online_migration_kwargs,
            **suspend_resume_kwargs,
            **boot_time_information_kwargs,
            **remote_console_kwargs,
            **authorized_administrators_kwargs,
            **virtual_cpu_details_kwargs,
            **memory_details_kwargs,
            **dynamic_memory_information_kwargs,
            **misc_interface_details_kwargs,
        )
        base_processors.save_raw_model(hpvmstatus_model, evidence_file)

        hpvmstatus_fetch_data_save_relation_and_model(
            hpvmstatus_each,
            'Storage Interface Details',
            mappings['storage_interface_details'],
            unix.HpvmstatusStorage,
            hpvmstatus_model,
            evidence_file,
        )
        hpvmstatus_fetch_data_save_relation_and_model(
            hpvmstatus_each,
            'Network Interface Details',
            mappings['network_interface_details'],
            unix.HpvmstatusNetwork,
            hpvmstatus_model,
            evidence_file,
        )


def process_setboot(match, evidence_file, model):
    setboot_match = match['body']
    setboot_groups = re.finditer(regexes.SETBOOT_INFORMATION, setboot_match, flags=re.MULTILINE)

    for setboot_group in setboot_groups:
        setboot_data = setboot_group.groupdict()
        if setboot_data['hyperthreading'] is not None:
            setboot_data['hyperthreading'] = [
                line.split(':')[1].strip()
                for line in setboot_data['hyperthreading'].replace('Hyperthreading', '').splitlines()
            ]
        else:
            setboot_data['hyperthreading'] = []
        setboot_model = model(**setboot_data)
        base_processors.save_raw_model(setboot_model, evidence_file)


def icapstatus(match, evidence_file, mappings):
    icapstatus_content = match['content']

    icapstatus_v1_match = re.search(regexes.ICAPSTATUS_V1, icapstatus_content, flags=re.MULTILINE)
    icapstatus_v2_match = re.search(regexes.ICAPSTATUS_V2, icapstatus_content, flags=re.MULTILINE)

    if icapstatus_v1_match:
        icapstatus_model = unix.Icapstatus(software_version=icapstatus_v1_match['software_version'])
        base_processors.save_raw_model(icapstatus_model, evidence_file)

        complex_information_elements = parse_lines_as_elements(icapstatus_v1_match['complex_information'])
        complex_information_model = unix.IcapstatusComplexInformation(**complex_information_elements)
        base_processors.save_raw_model(complex_information_model, evidence_file)
        db.save_relation(icapstatus_model, relations.Contains(), complex_information_model)

        icapstatus_store_model_with_mapping_and_length(
            re.search(
                regexes.ICAPSTATUS_NPARTITION_RESOURCE_SUMMARY,
                icapstatus_v1_match['npartition_resource_summary'],
                flags=re.MULTILINE,
            )['body'],
            12,
            mappings['npartition_resource_summary'],
            unix.IcapstatusNpartitionResourceSummary,
            icapstatus_model,
            evidence_file,
        )
        icapstatus_store_model_with_mapping_and_length(
            re.search(
                regexes.ICAPSTATUS_VPARTITION_RESOURCE_SUMMARY,
                icapstatus_v1_match['vpartition_resource_summary'],
                flags=re.MULTILINE,
            )['body'],
            10,
            mappings['vpartition_resource_summary'],
            unix.IcapstatusVpartitionResourceSummary,
            icapstatus_model,
            evidence_file,
        )
    if icapstatus_v2_match:
        icapstatus_information_elements = parse_lines_as_elements(icapstatus_v2_match['icapstatus'])
        icapstatus_model = unix.Icapstatus(**icapstatus_information_elements)
        base_processors.save_raw_model(icapstatus_model, evidence_file)

        if icapstatus_v2_match['local_virtual_partition_status']:
            local_virtual_partition_elements = parse_lines_as_elements(
                icapstatus_v2_match['local_virtual_partition_status'],
            )
            icapstatus_local_virtual_partition_model = unix.IcapstatusLocalVirtualPartitionStatus(
                **local_virtual_partition_elements,
            )
            base_processors.save_raw_model(icapstatus_local_virtual_partition_model, evidence_file)

            db.save_relation(icapstatus_model, relations.Contains(), icapstatus_local_virtual_partition_model)

        local_npartition_elements = parse_lines_as_elements(icapstatus_v2_match['local_npartition_status'])
        if icapstatus_v2_match['npartition_status_date']:
            local_npartition_elements['icap_date'] = icapstatus_v2_match['npartition_status_date']

        icapstatus_local_npartition_model = unix.IcapstatusLocalNpartitionStatus(**local_npartition_elements)
        base_processors.save_raw_model(icapstatus_local_npartition_model, evidence_file)

        db.save_relation(icapstatus_model, relations.Contains(), icapstatus_local_npartition_model)

        instant_capacity_summary_elements = parse_lines_as_elements(icapstatus_v2_match['instant_capacity'])
        insufficient_rights_key = 'number_of_cores_that_must_be_deactivated_(insufficient_usage_rights)'
        if insufficient_rights_key in instant_capacity_summary_elements:
            instant_capacity_summary_elements['number_of_cores_that_must_be_deactivated'] = (
                instant_capacity_summary_elements[insufficient_rights_key]
            )
            instant_capacity_summary_elements.pop(insufficient_rights_key)

        instant_capacity_summary_model = unix.IcapstatusInstantCapacityResourceSummary(
            **instant_capacity_summary_elements,
        )
        base_processors.save_raw_model(instant_capacity_summary_model, evidence_file)

        db.save_relation(icapstatus_model, relations.Contains(), instant_capacity_summary_model)

        instant_capacity_resource_allocation = re.search(
            regexes.INSTANT_CAPACITY_RESOURCE_ALLOCATION,
            icapstatus_v2_match['icap_allocation'],
            flags=re.MULTILINE,
        )
        data = base_processors.read_table(
            instant_capacity_resource_allocation['header'],
            instant_capacity_resource_allocation['format'],
            instant_capacity_resource_allocation['body'],
            column_names=[
                'npar_id',
                'total_cores',
                'intended_active_cores',
                'actual_active_cores',
                'inactive',
                'runs_icap',
                'npar_name',
            ],
            keep_default_na=False,
        )
        data['inactive_cells'] = ''
        data['inactive_cores'] = ''
        data['inactive_memory'] = ''
        for index, row in enumerate(data['inactive']):
            try:
                inactive_cores, inactive_memory1, inactive_memory2, inactive_cells = row.split()
                data['inactive_cores'][index] = inactive_cores
                data['inactive_memory'][index] = f'{inactive_memory1} {inactive_memory2}'
                data['inactive_cells'][index] = inactive_cells
            except ValueError:
                raise exceptions.ProcessingError(
                    f'Unexpected data length. Expected length 4 but got {len(row.split())}. Data: {row.split()}.',
                )
        data = data.drop('inactive', axis=1)
        for row_kwargs in data.to_dict('records'):
            instant_capacity_resource_allocation_model = unix.IcapstatusAllocationOfIcapResourcesAmongNpartitions(
                **row_kwargs,
            )
            base_processors.save_raw_model(instant_capacity_resource_allocation_model, evidence_file)

            db.save_relation(icapstatus_model, relations.Contains(), instant_capacity_resource_allocation_model)


def parse_lines_as_elements(match_object):
    match_lines = match_object.splitlines()
    elements = {}

    for line in match_lines:
        line_key, _, line_value = line.partition(':')
        elements[line_key.strip().replace(' ', '_').replace('-', '').lower()] = line_value.strip()

    return elements


def icapstatus_store_model_with_mapping_and_length(lines, length, mapping, model, icapstatus_model, evidence_file):
    for line in lines.splitlines():
        line_elements = line.split()
        if len(line_elements) == length:
            kwargs = {mapping[index]: element for index, element in enumerate(line_elements)}
            model_object = model(**kwargs)
            base_processors.save_raw_model(model_object, evidence_file)
            db.save_relation(icapstatus_model, relations.Contains(), model_object)
        else:
            raise exceptions.ProcessingError(
                f'Unexpected data length: {len(line_elements)}. Data: {line_elements}. Model: {model}',
            )


def vparstatus_w_processor(match, evidence_file):
    vparstatus_raw_model = unix.VparstatusW(local_virtual_partition_name=match['vpar_name'])
    base_processors.save_raw_model(vparstatus_raw_model, evidence_file)


def vparstatus_processor(match, evidence_file, mappings):
    vparstatus_content = match['content']

    virtual_partition_headers = {
        'virtual_partition_v1': r'Boot\nVirtual Partition Name +State +Attributes +Kernel Path +Opts',
        'virtual_partition_v2': r'Num +Name +RunState +State',
    }

    virtual_partition_resource_summary_headers = {
        'virtual_partition_resource_summary_v1': r'CPU +Num +Memory \(MB\)(?: +)?\n +CPU +Bound\/ +IO +\# Ranges\/(?: +)?\nVirtual Partition Name + Min\/Max +Unbound +devs +Total MB +Total MB',
        'virtual_partition_resource_summary_v2': r' +CPU +Num +Num +Memory Granularity(?: +)?\nVirtual Partition Name +Min\/Max +CPUs +IO +ILM +CLM(?: +)?',
        'virtual_partition_resource_summary_v3': r' +Memory \(MB\)(?: +)?\n +ILM +CLM(?: +)?\n +\# User +\# User(?: +)?\nVirtual Partition Name +Ranges\/MB +Total MB +Ranges\/MB +Total MB(?: +)?',
        'virtual_partition_resource_summary_v4': r'Virtual Partition +CPU +Num +Num +Granularity +Total MB(?: +)?\nNum +Name +Min\/Max +CPUs +IO +ILM +SLM +ILM +SLM(?: +)?',
    }

    for variant, header in virtual_partition_headers.items():
        virtual_partition_match = re.search(
            regexes.VPARSTATUS_TABLE.format(header=header, table_name='Virtual Partition'),
            vparstatus_content,
            flags=re.MULTILINE,
        )
        if virtual_partition_match:
            column_names = mappings[variant]['column_names']
            model = mappings[variant]['model']
            mapping = mappings[variant]['mapping']

            virtual_partition_data = read_table_vparstatus(
                virtual_partition_match.group('header'),
                virtual_partition_match.group('format').strip(),
                virtual_partition_match.group('body'),
                column_names=column_names,
            )
            if 'attributes' in virtual_partition_data:
                virtual_partition_data['attributes'] = virtual_partition_data['attributes'].str.split(',')
            base_processors.save_data_to_model_with_mapping(virtual_partition_data, evidence_file, model, mapping)

    for variant, header in virtual_partition_resource_summary_headers.items():
        virtual_partition_resource_summary_match = re.search(
            regexes.VPARSTATUS_TABLE.format(header=header, table_name='Virtual Partition Resource Summary'),
            vparstatus_content,
            flags=re.MULTILINE,
        )
        if virtual_partition_resource_summary_match:
            column_names = mappings[variant]['column_names']
            model = mappings[variant]['model']
            mapping = mappings[variant]['mapping']

            if variant == 'virtual_partition_resource_summary_v1':
                format_line = virtual_partition_resource_summary_match.group('format').strip() + '=='
                virtual_partition_resource_summary_data = read_table_vparstatus(
                    virtual_partition_resource_summary_match.group('header'),
                    format_line,
                    virtual_partition_resource_summary_match.group('body'),
                    column_names=column_names,
                )
            else:
                virtual_partition_resource_summary_data = read_table_vparstatus(
                    virtual_partition_resource_summary_match.group('header'),
                    virtual_partition_resource_summary_match.group('format').strip(),
                    virtual_partition_resource_summary_match.group('body'),
                    column_names=column_names,
                )

            if 'cpu_min_max' in virtual_partition_resource_summary_data:
                virtual_partition_resource_summary_data[['cpu_min', 'cpu_max']] = (
                    virtual_partition_resource_summary_data['cpu_min_max'].str.split('/ ', expand=True)
                )
                virtual_partition_resource_summary_data['cpu_max'] = virtual_partition_resource_summary_data[
                    'cpu_max'
                ].str.strip()
                virtual_partition_resource_summary_data.drop('cpu_min_max', inplace=True, axis=1)

            if 'cpu_min_max_bound_unbound' in virtual_partition_resource_summary_data:
                virtual_partition_resource_summary_data[['cpu_min', 'cpu_max', 'cpu_bound', 'cpu_unbound']] = (
                    virtual_partition_resource_summary_data['cpu_min_max_bound_unbound']
                    .str.replace('/', ' ')
                    .str.split(expand=True)
                )
                virtual_partition_resource_summary_data.drop('cpu_min_max_bound_unbound', inplace=True, axis=1)

            if 'memory_ranges_total' in virtual_partition_resource_summary_data:
                memory_range_and_total_list = virtual_partition_resource_summary_data['memory_ranges_total'].str.split()
                memory_range_per_mb_list = []
                memory_total_mb_list = []
                processed_memory_range_list, processed_total_mb_list = split_combined_columns(
                    memory_range_and_total_list,
                    memory_range_per_mb_list,
                    memory_total_mb_list,
                    combine_count=2,
                )
                virtual_partition_resource_summary_data['memory_range_per_total_mb'] = processed_memory_range_list
                virtual_partition_resource_summary_data['memory_total_mb'] = processed_total_mb_list
                virtual_partition_resource_summary_data.drop('memory_ranges_total', inplace=True, axis=1)

            if 'user_range_and_total_ilm' in virtual_partition_resource_summary_data:
                user_range_and_total_ilm_list = virtual_partition_resource_summary_data[
                    'user_range_and_total_ilm'
                ].str.split()
                user_range_per_mb_ilm_list = []
                total_mb_ilm_list = []
                processed_user_range_list, processed_total_mb_list = split_combined_columns(
                    user_range_and_total_ilm_list,
                    user_range_per_mb_ilm_list,
                    total_mb_ilm_list,
                    combine_count=2,
                )
                virtual_partition_resource_summary_data['user_range_per_mb_ilm'] = processed_user_range_list
                virtual_partition_resource_summary_data['total_mb_ilm'] = processed_total_mb_list
                virtual_partition_resource_summary_data.drop('user_range_and_total_ilm', inplace=True, axis=1)

            if 'user_range_and_total_clm' in virtual_partition_resource_summary_data:
                user_range_and_total_clm_list = virtual_partition_resource_summary_data[
                    'user_range_and_total_clm'
                ].str.split()
                user_range_per_mb_clm_list = []
                total_mb_clm_list = []
                processed_user_range_list, processed_total_mb_list = split_combined_columns(
                    user_range_and_total_clm_list,
                    user_range_per_mb_clm_list,
                    total_mb_clm_list,
                    combine_count=2,
                )
                virtual_partition_resource_summary_data['user_range_per_mb_clm'] = processed_user_range_list
                virtual_partition_resource_summary_data['total_mb_clm'] = processed_total_mb_list
                virtual_partition_resource_summary_data.drop('user_range_and_total_clm', inplace=True, axis=1)

            base_processors.save_data_to_model_with_mapping(
                virtual_partition_resource_summary_data,
                evidence_file,
                model,
                mapping,
            )


def vparstatus_d_processor(match, evidence_file, model, mappings):
    vparstatus_content = match['content']

    vparstatus_headers = {
        'variant1': r'CPU +Config Assigned to +Sibling Information\npath +Status Num Name + Path +Num Name',
        'variant2': r'CPU +Cell Config +Sibling Information\npath +CPU HPA +ID +Status +Assigned to +Path /vPar name',
        'variant3': r'CPU +Cell Config +Sibling Information\npath +CPU LID +ID +Status +Assigned to +Path /vPar name',
    }

    for variant, header in vparstatus_headers.items():
        vparstatus_match = re.search(
            regexes.VPARSTATUS_TABLE_WITHOUT_NAME.format(header=header),
            vparstatus_content,
            flags=re.MULTILINE,
        )
        if vparstatus_match:
            vparstatus_column_names = mappings[variant]['column_names']
            vparstatus_mapping = mappings[variant]['mapping']

            vparstatus_data = read_table_vparstatus(
                vparstatus_match.group('header'),
                vparstatus_match.group('format').strip(),
                vparstatus_match.group('body'),
                column_names=vparstatus_column_names,
            )

            if 'sibling_information_path_name' in vparstatus_data:
                vparstatus_data[['sibling_information_path', 'sibling_information_name']] = vparstatus_data[
                    'sibling_information_path_name'
                ].str.split(expand=True)
                vparstatus_data.drop('sibling_information_path_name', inplace=True, axis=1)

            base_processors.save_data_to_model_with_mapping(vparstatus_data, evidence_file, model, vparstatus_mapping)


def read_table_vparstatus(header, column_format, body, column_names=None, delimiter=' '):
    """Convert a fixed format table to a DataFrame similarly to read_table in the base processors.

    The main difference with the base processors is that, if there is an offset (more than 1 space)
    in between the delimiters, it will increment the character lengths required by 1 for the previous
    element that is not equal to 1 and remove the entries where there are more than 1 spaces.

    """
    widths = [len(match[0]) for match in re.finditer(f'=+{delimiter}*', column_format)]

    if column_names:
        column_names = base_processors.take(len(widths), column_names)
    else:
        column_names = [name.replace(' ', '_') for name in base_processors.chunk_string(header, widths, delimiter)]
    data = read_fwf(
        StringIO(body),
        widths=widths,
        header=None,
        names=column_names,
        dtype=str,
        delimiter='\t ' + delimiter,
    )
    data.fillna('', inplace=True)
    return data


def split_combined_columns(input_list, list1, list2, combine_count):
    """This function splits a column into two columns where the original column consists of two different pieces of data."""
    for items in input_list:
        new_column = ''
        filled_count = 0
        for item in items:
            if item != '':
                filled_count += 1
            new_column += item
            if filled_count == combine_count:
                list1.append(new_column)
                break
        list2.append(items[-1])
    if len(list1) < len(list2):
        difference = len(list2) - len(list1)
        list1.extend([''] * difference)
    return list1, list2


def process_oracle_release(match, evidence_file):
    processed_oracle_release = unix.OracleRelease(release=match['body'])
    base_processors.save_raw_model(processed_oracle_release, evidence_file)


def process_lscpu(match, evidence_file, model, mapping):
    lscpu_match = match['body']
    lscpu_lines = lscpu_match.splitlines()

    node_lines = []
    vulnerability_lines = []

    lscpu_mapped = {}
    for line in lscpu_lines:
        key, _, value = line.partition(': ')
        if key.startswith('Vulnerability'):
            vulnerability_lines.append(line)
        elif key.startswith('NUMA node') and key.strip().endswith(' CPU(s)'):
            node_lines.append(line)
        else:
            stripped_key = key.strip()
            lscpu_mapped[stripped_key] = value.strip()

    unmapped_keys = {key: value for key, value in lscpu_mapped.items() if key not in mapping}
    if unmapped_keys:
        raise exceptions.MappingKeyNotFoundError(
            f'Unable to parse data for: "{unmapped_keys}", unknown mapping.',
        )

    kwargs = {value: lscpu_mapped[key] for key, value in mapping.items() if key in lscpu_mapped}
    lscpu_model = model(**kwargs)
    base_processors.save_raw_model(lscpu_model, evidence_file)

    for node_line in node_lines:
        key, _, value = node_line.partition(': ')
        stripped_key = key.replace('NUMA node', '').replace(' CPU(s)', '').strip()

        lscpu_node_model = unix.LscpuNumaNodes(
            cpus=value.strip(),
            node_number=stripped_key,
        )
        base_processors.save_raw_model(lscpu_node_model, evidence_file)

        db.save_relation(lscpu_model, relations.Contains(), lscpu_node_model)

    for vulnerability_line in vulnerability_lines:
        key, _, value = vulnerability_line.partition(': ')
        stripped_key = key.replace('Vulnerability ', '').strip()

        lscpu_vulnerability_model = unix.LscpuVulnerabilities(
            name=stripped_key,
            text=value.strip(),
        )
        base_processors.save_raw_model(lscpu_vulnerability_model, evidence_file)

        db.save_relation(lscpu_model, relations.Contains(), lscpu_vulnerability_model)


def process_virsh_list(match, evidence_file):
    virsh_list_table = re.search(regexes.VIRSH_LIST_TABLE, match['body'], flags=re.MULTILINE)
    if virsh_list_table:
        data = read_csv(
            StringIO(
                f'{virsh_list_table["header"]}\n{virsh_list_table["body"]}',
            ),
            skipinitialspace=True,
            delimiter=r'\s\s+',
            names=['vm_id', 'name', 'state'],
            header=0,
            dtype=str,
        )
        for row_kwargs in data.to_dict('records'):
            virsh_list_model = unix.VirshList(**row_kwargs)
            base_processors.save_raw_model(virsh_list_model, evidence_file)


def process_virsh_virtual_machines(match, evidence_file, mapping):
    virsh_virtual_machines_section = match['body']
    virsh_virtual_machines_groups = re.finditer(
        regexes.VIRSH_VIRTUAL_SECTION_EACH,
        virsh_virtual_machines_section,
        flags=re.MULTILINE,
    )

    if not virsh_virtual_machines_groups:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')

    for virsh_virtual_machines_group in virsh_virtual_machines_groups:
        virtual_name, cpu_sections = virsh_virtual_machines_group.group('virtual_name', 'cpu_sections')
        virsh_virtual_model = unix.VirshVirtual(name=virtual_name)
        base_processors.save_raw_model(virsh_virtual_model, evidence_file)

        lines = cpu_sections.splitlines()
        cpu_groups = [list(cpu_lines) for has_content, cpu_lines in groupby(lines, key=bool) if has_content]
        for cpu_group in cpu_groups:
            virsh_cpu_kwargs = {}
            for line in cpu_group:
                key, _, value = line.partition(': ')
                virsh_cpu_kwargs[mapping[key]] = value.strip()
            virsh_cpu_model = unix.VirshCpu(**virsh_cpu_kwargs)
            base_processors.save_raw_model(virsh_cpu_model, evidence_file)
            db.save_relation(virsh_virtual_model, relations.Contains(), virsh_cpu_model)


def none_if_dashed(value):
    if value == '--':
        return None
    else:
        return value
