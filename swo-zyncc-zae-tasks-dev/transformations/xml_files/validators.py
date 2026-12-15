# %%
from functools import partial

from raw_data_loading import xml_utils
from transformations import base_validators, exceptions, lookup_tables
from transformations.utils import IGNORED
from transformations.xml_files import transformers


def product_with_release_version_is_in_lookup_table(value, raw_data_model, table, table_name):
    """Combine the different level fields into one version.

    If one of the fields is not there the rest will still be joined.

    i.e. {level}.{ServicePackLevel}.{PatchLevel} or {level}.{ServicePackLevel}

    """
    try:
        found_value = transformers.lookup_product_with_release_version(value, raw_data_model, table)
    except KeyError as key_error:
        key = key_error.args[0]
        if table_name:
            raise exceptions.ValidationError(
                f"Tuple {base_validators.tuple_string(key)} is not found in the '{table_name}' lookup table",
            )
        else:
            raise exceptions.ValidationError(
                f'Tuple {base_validators.tuple_string(key)} is not found in the lookup table',
            )

    if found_value == IGNORED:
        raise exceptions.IgnoranceError(f"Value '{value}' is ignored")


def distribution_feature_component_is_in_lookup_table(value, raw_data_model, table, table_name):
    """Concat the distribution_feature_component elements into one lowercase string string and validate it.

    e.g.: 'weblogic serverciecfg_wls_shared_externaloracle.fmwconfig.common.wls.shared.external'

    TODO: use tuples for lookup instead a concatenated string.

    """
    feature = value.getparent().getparent()
    distribution = feature.getparent().getparent()
    lookup_value = f'{distribution.get("name")}{feature.get("name")}{value.get("name")}'.lower()

    base_validators.is_in_lookup_table(lookup_value, raw_data_model, table, table_name)


def contains_domain(value, raw_data_model):
    """Check if a domain name could be extracted from the value."""
    domain_path = value.rstrip('/\\')

    if '/' not in domain_path and '\\' not in domain_path:
        raise exceptions.ValidationError(f"Can not extract domain name from value '{value}'")


def validate_ias_component_data(value, raw_data_model):
    is_in_lookup = partial(
        base_validators.is_in_lookup_table_tuple,
        raw_data_model=raw_data_model,
        table=lookup_tables.fmw.opmn.IAS_COMPONENTS,
        table_name='fmw.opmn.IAS_COMPONENTS',
        xpaths=True,
    )

    process_types = xml_utils.perform_xpath(value, './ias:process-type')

    if process_types:
        for process_type in process_types:
            is_in_lookup(
                process_type,
                fields=[
                    '../@id',
                    '../@type',
                    './@id',
                    './@module-id',
                    './ias:process-set/@id',
                ],
            )
    else:
        # Fall back to using only the component information if there are no process_types
        is_in_lookup(
            value,
            fields=[
                './@id',
                './@type',
                # The remaining fields should not exist
                './@thisdoesnotexist',
                './@thisdoesnotexist',
                './@thisdoesnotexist',
            ],
        )


def comps_comp_is_in_lookup_table_tuple(value, raw_data_model, table, fields, table_name):
    """Validate the tuple lookup and add the description text if there is a ValidationError."""
    try:
        base_validators.is_in_lookup_table_tuple(value, raw_data_model, table, fields, table_name, xpaths=True)
    except exceptions.ValidationError as error:
        validation_message = str(error)
        description = ''.join(xml_utils.perform_xpath(value, './DESC/text()'))
        raise exceptions.ValidationError(f"{validation_message}. Description: '{description}'.")


def registry_distribution_product_family_is_in_lookup_table(value, raw_data_model, table, table_name):
    """Validate the lookup and add the associated distribution text if there is a ValidationError."""
    try:
        base_validators.is_in_lookup_table(value.get('name'), raw_data_model, table, table_name)
    except exceptions.ValidationError as error:
        validation_message = str(error)
        distribution_name = value.getparent().getparent().get('name')
        distribution_version = value.getparent().getparent().get('version')
        raise exceptions.ValidationError(
            f"{validation_message}. Distribution: '{distribution_name + distribution_version}'.",
        )
