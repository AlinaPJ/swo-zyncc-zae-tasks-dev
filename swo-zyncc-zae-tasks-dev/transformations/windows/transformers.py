# %%
from contextlib import suppress

from transformations import lookup_tables
from transformations.base_transformers import lookup, lookup_or_partial, make_integer, make_lowercase
from transformations.utils import VALID


def win32_process_arguments(value, raw_data_model):
    """Get software components indicated by processes in ps commands.

    If a lookup table returns the VALID sentinel that means the command, argument key,
    or argument value is fine, but can be ignored.

    """
    software = []

    _, _, arguments = value.partition(' ')

    for argument in arguments.split(' '):
        with suppress(KeyError):
            # TODO: Improve handling of arguments not found in lookup tables
            if '=' in argument:
                argument_key, _, argument_value = argument.partition('=')
                result = lookup(argument_key, raw_data_model, lookup_tables.fmw.argument_keys.ARGUMENT_KEYS)
                if result != VALID:
                    if 'software_component' in result:
                        software.append(result['software_component'])
                    if 'argument_value_lookup' in result:
                        if result['argument_value_lookup'] == 'fmw.installation_paths.INSTALLATION_PATHS':
                            result = lookup_or_partial(
                                argument_value,
                                raw_data_model,
                                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                            )
                        else:
                            result = lookup(
                                argument_value,
                                raw_data_model,
                                lookup_tables.lookup_table_lookup[result['argument_value_lookup']],
                            )

                        if result != VALID:
                            software.append(result)
            else:
                # Handle standalone arguments
                result = lookup_or_partial(
                    argument,
                    raw_data_model,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                )
                if result != VALID:
                    software.append(result)

    return {
        'software': software,
    }


def oracleservice_to_db_instance(value, raw_data_model):
    value = value.partition('OracleService')[2].partition(' ')[0]
    return make_lowercase(value, raw_data_model, field_name='name')


def is_integer_patch_not_available_error(value, raw_data_model, field_name, allow_none=False):
    if allow_none and value is None:
        return {}

    if value.startswith('PATCH NOT AVAILABLE'):
        return {}
    else:
        return make_integer(value, raw_data_model, field_name=field_name, allow_none=allow_none)
