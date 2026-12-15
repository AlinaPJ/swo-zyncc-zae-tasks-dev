# %%
from contextlib import suppress

import regex as re

from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_transformers, base_validators, exceptions, lookup_tables
from transformations.exceptions import ValidationError
from transformations.utils import VALID


def win32_process_arguments(value, raw_data_model):
    """Validate if the win32 process (including arguments) is in the lookup tables."""
    # first validate the executable path, only continue to arguments if valid
    executable_path = raw_data_model.executablepath

    # suppress ValidationError but allow IgnoranceError
    with suppress(exceptions.ValidationError):
        base_validators.is_in_lookup_or_partial(
            executable_path,
            raw_data_model,
            table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
            partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
            table_name='fmw.installation_paths.INSTALLATION_PATHS',
            partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
        )

    messages = set()
    _, _, arguments = value.partition(' ')

    for argument in arguments.split(' '):
        if '=' in argument:
            argument_key, _, argument_value = argument.partition('=')
            try:
                base_validators.is_in_lookup_table(
                    argument_key,
                    raw_data_model,
                    lookup_tables.fmw.argument_keys.ARGUMENT_KEYS,
                    'fmw.argument_keys.ARGUMENT_KEYS',
                )
            except exceptions.ValidationError as error:
                messages.add(str(error))
            else:
                # If found, actually perform the lookup to check if the argument value needs to be looked up
                result = base_transformers.lookup(
                    argument_key,
                    raw_data_model,
                    lookup_tables.fmw.argument_keys.ARGUMENT_KEYS,
                )
                if result != VALID and 'argument_value_lookup' in result:
                    try:
                        if result['argument_value_lookup'] == 'fmw.installation_paths.INSTALLATION_PATHS':
                            validation_message = base_validators.is_in_lookup_or_partial(
                                argument_value,
                                raw_data_model,
                                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                                table_name='fmw.installation_paths.INSTALLATION_PATHS',
                                partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                            )
                            if validation_message:
                                messages.update(validation_message)
                        else:
                            base_validators.is_in_lookup_table(
                                argument_value,
                                raw_data_model,
                                lookup_tables.lookup_table_lookup[result['argument_value_lookup']],
                                result['argument_value_lookup'],
                            )
                    except exceptions.ValidationError as error:
                        messages.add(str(error))
        else:
            try:
                # Handle standalone arguments
                validation_message = base_validators.is_in_lookup_or_partial(
                    argument,
                    raw_data_model,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                    table_name='fmw.installation_paths.INSTALLATION_PATHS',
                    partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                )
                if validation_message:
                    messages.update(validation_message)
            except exceptions.ValidationError as error:
                messages.add(str(error))

    return messages


def related_win32_computer_system_indicates_physical(value, raw_data_model):
    """Validate if a machine is physical based on Win32ComputerSystem manufacturer."""
    path_to_win32_computersystem = raw_paths.WindowsRawMachine.to_win32_computer_system_via_evidence_file
    result = db.get_related_iter(
        raw_data_model,
        path_to_win32_computersystem,
    )

    if result and result[0].manufacturer:
        with suppress(exceptions.ValidationError):
            base_validators.lookup_machine_model_and_vendor(
                result[0].model,
                result[0],
                vendor_attribute='manufacturer',
                table_type='physical',
            )


def contains_oracleservice(value, raw_data_model):
    if re.search(r'OracleService\w+', value):
        return None
    raise ValidationError(f'"{value}" does not contain an "OracleService" value.')


def is_integer_patch_not_available_error(value, raw_data_model, allow_none=False):
    if not allow_none:
        base_validators.is_not_none(value, raw_data_model)
    elif value is None:
        return None

    if not value.startswith('PATCH NOT AVAILABLE'):
        base_validators.is_positive_integer(value, raw_data_model, allow_none=allow_none)
