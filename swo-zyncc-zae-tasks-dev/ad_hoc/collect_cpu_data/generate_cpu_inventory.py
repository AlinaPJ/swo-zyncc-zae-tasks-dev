# %%
import subprocess

from string import ascii_letters, digits

import pandas
import regex as re

from numpy import nan

from taskrunner.consts import settings
from taskrunner.managers import format_python

from ad_hoc.collect_cpu_data import collect_amd_cpu_data, collect_intel_cpu_data

INVENTORY_OUTPUT_PATH = settings.tasks_path / 'inventory/cpus.py'
ALLOWED_CHARACTERS = ascii_letters + digits + '_'
INVENTORY_ENUM_TEMPLATE = '''\
# %%
from enum import unique

from inventory.utils import StrOrderedEnum


@unique
class CpuRepo(StrOrderedEnum):
    """Repository for CPU models.

    Member names use the following format:
        - MANUFACTURER_FAMILY_MODEL

    The following fields are supported:
        - base_speed (optional, int)
        - family (str)
        - manufacturer (str)
        - model (str)
        - number_of_cores (optional, int)
        - number_of_threads (optional, int)
        - threads_per_core (optional, int)

    AMD sources are from https://www.amd.com/en/products/specifications/processors.html
    Intel sources are from https://www.intel.com/content/www/us/en/ark.html

    """
'''

ENTRY_TEMPLATE = """\
    {name} = {{{base_speed}'family': '{family}', 'manufacturer': '{manufacturer}', 'model': '{model}'{number_of_cores}{number_of_threads}{threads_per_core}}}
"""


def make_name(row):
    """Ensure a string can be used as a valid Enum name.

    Also ensure the name starts with the manufacturer.

    """
    name = f'{row["manufacturer"]}_{row["family"]}_{row["model"]}'
    name = ''.join(character if character in ALLOWED_CHARACTERS else '_' for character in name)
    name = re.sub(r'_+', '_', name).strip('_').upper()

    return name


def int_or_nan(value):
    """Try converting value to an integer, fallback to nan if it can't be converted."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return nan


def clean_family(row):
    """Clean CPU family value, removing unnecessary information."""
    replace_regex = re.compile(
        r'\b(business class|(co)?processors?|scalable|legacy|mobile|desktop|laptop|product|family|series( \w)?)\b',
        re.IGNORECASE,
    )
    character_regex = re.compile(r'[™®()]', re.IGNORECASE)
    rstrip_variations_regex = re.compile(r'\b(with|for) .*', re.IGNORECASE)
    generations_regex = re.compile(r'\b\d{,2}(th|rd|nd|st) gen(eration)?\b', re.IGNORECASE)
    version_regex = re.compile(r'\bv\d\b', re.IGNORECASE)
    whitespaces_regex = re.compile(r'  +')

    family = row['family'].lower()
    family = family.replace(row['manufacturer'], '')
    family = replace_regex.sub('', family)
    family = character_regex.sub('', family)
    family = rstrip_variations_regex.sub('', family)
    family = generations_regex.sub('', family)
    family = version_regex.sub('', family)
    family = whitespaces_regex.sub(' ', family)
    family = family.strip(' -')

    return family


def clean_model(row):
    """Clean CPU model value, removing unnecessary information."""
    character_regex = re.compile(r'[™®()+,]', re.IGNORECASE)
    fsb_specs_regex = re.compile(r'\d+\.?\d+e? [mg]hz \d+[km] cache \d+ mhz fsb', re.IGNORECASE)
    optane_specs_regex = re.compile(r'\d+m cache up to \d+.?\d+ [mg]hz includes optane memory', re.IGNORECASE)
    replace_keywords_regex = re.compile(
        r'\b((co)?processors?|supporting ht technology|oem only|apu|mobile|series|microsoft surface edition|extreme edition)\b',
        re.IGNORECASE,
    )
    rstrip_variations_regex = re.compile(r'\b(with|for).*', re.IGNORECASE)
    generations_regex = re.compile(r'\b\d{,2}(th|rd|nd|st) gen(eration)?\b', re.IGNORECASE)
    # This is used multiple times, that way regexes don't have to account for multiple spaces after a previous replace
    whitespaces_regex = re.compile(r'  +')

    model = row['model'].lower()
    model = model.replace('\u200b', '')
    model = model.replace(row['manufacturer'], '')
    model = character_regex.sub('', model)
    model = whitespaces_regex.sub(' ', model)
    model = fsb_specs_regex.sub('', model)
    model = optane_specs_regex.sub('', model)
    model = replace_keywords_regex.sub('', model)
    model = rstrip_variations_regex.sub('', model)
    model = generations_regex.sub('', model)
    model = whitespaces_regex.sub(' ', model)
    model = model.strip(' -')

    return model


def strip_family_from_model(row):
    """Strip family from model."""
    family_components = row['family'].split()
    replace_regex = re.compile(rf'(\b({"|".join(family_components)})-?\b)', re.IGNORECASE)
    whitespaces_regex = re.compile(r'  +')

    model = row['model'].replace(row['family'], '')
    model = replace_regex.sub('', model)
    model = whitespaces_regex.sub(' ', model)
    model = model.strip(' -')

    return model


def append_speed(row):
    return f'{row["name"]}_{row["base_speed"]}MHZ'


def convert_to_mhz(speed):
    """Convert base speed strings to integer MHz.

    Try to identify if the value contains MHz or GHz and convert it accordingly.

    """
    if pandas.isna(speed):
        return nan
    elif 'GHz' in speed:
        return int(float(speed.removesuffix('GHz')) * 1000)
    elif 'MHz' in speed:
        return int(float(speed.removesuffix('MHz')))
    else:
        raise ValueError(f'Unexpected value for base clock: {speed}')


def process_collected_cpu_data(raw_data):
    """Transform raw_data (dict of dicts) to Enum entries as text.

    Args:
        raw_data: list of dictionaries which is scraped from the manufacturers official website.
            Each dictionary can have the following keys:
            - base_speed
            - family
            - manufacturer
            - model
            - number_of_cores
            - number_of_threads

    Returns:
        A multiline string with Enum entries.
    """
    # Create new DataFrame and fill it with the raw data from raw_data_keys() and raw_data.values()
    data = pandas.DataFrame(
        raw_data,
        columns=[
            'base_speed',
            'family',
            'manufacturer',
            'model',
            'name',
            'number_of_cores',
            'number_of_threads',
            'threads_per_core',
        ],
    )
    data = data.dropna(subset='family')

    # Clean the data
    data['family'] = data.apply(clean_family, axis=1)
    data['model'] = data.apply(clean_model, axis=1)
    data['model'] = data.apply(strip_family_from_model, axis=1)
    data['name'] = data.apply(make_name, axis=1)

    # Ensure counts are integers (the dtype 'Int64' supports NaNs which are floats)
    data['number_of_cores'] = data['number_of_cores'].apply(int_or_nan).astype('Int64')
    data['number_of_threads'] = data['number_of_threads'].apply(int_or_nan).astype('Int64')

    # Calculate threads per core
    data['threads_per_core'] = (data['number_of_threads'] / data['number_of_cores']).astype('Int64')

    # Convert speed to integer [MHz]
    data['base_speed'] = data['base_speed'].apply(convert_to_mhz).astype('Int64')

    # Remove exact duplicates
    data = data.drop_duplicates(ignore_index=True)

    # Append speed if names are equal but speed differs
    differ_in_speed = data[
        data.duplicated(subset=['name'], keep=False) & ~data.duplicated(subset=['name', 'base_speed'], keep=False)
    ]
    data.loc[differ_in_speed.index, 'name'] = data.iloc[differ_in_speed.index].apply(append_speed, axis=1)

    # Remove duplicates with the same name, keeping the one with least amount of missing fields
    # This might be semi-random if some also have the same number of missing fields.
    data['missing_fields'] = data.isna().sum(axis=1)
    data = data.sort_values(['name', 'missing_fields'])
    data = data.drop_duplicates(subset=['name'])

    data = data.drop('missing_fields', axis=1)
    data = data.reset_index(drop=True)

    return data


def convert_to_code(data):
    """Convert the DataFrame to code suitable for a single module."""
    code = INVENTORY_ENUM_TEMPLATE

    for row in data.to_dict('records'):
        keep_number_of_cores = not pandas.isna(row['number_of_cores'])
        keep_number_of_threads = not pandas.isna(row['number_of_threads'])
        keep_threads_per_core = not pandas.isna(row['threads_per_core'])
        code += ENTRY_TEMPLATE.format(
            name=row['name'],
            base_speed=f"'base_speed': {row['base_speed']}, " if row['base_speed'] else '',
            family=row['family'],
            manufacturer=row['manufacturer'],
            model=row['model'],
            number_of_cores=f", 'number_of_cores': {row['number_of_cores']}" if keep_number_of_cores else '',
            number_of_threads=(f", 'number_of_threads': {row['number_of_threads']}" if keep_number_of_threads else ''),
            threads_per_core=(f", 'threads_per_core': {row['threads_per_core']}" if keep_threads_per_core else ''),
        )

    return code


if __name__ == '__main__':
    raw_data = [
        *collect_amd_cpu_data.generate_amd_cpu_raw_data(),
        *collect_intel_cpu_data.generate_intel_cpu_raw_data(),
    ]
    data = process_collected_cpu_data(raw_data)

    code = convert_to_code(data)

    INVENTORY_OUTPUT_PATH.write_text(code)
    format_python(INVENTORY_OUTPUT_PATH)

    # Check if any duplicate entries exist or other issues remain with the generated output
    subprocess.run(['ruff', 'check', INVENTORY_OUTPUT_PATH], cwd=settings.tasks_path, check=True)
