# %%
"""This logic handles the mapping of product names between the SCO report (Entitlements) and the Required Licenses report (RequiredLicenses, i.e. Licenses/ProductName)."""

import re

from inventory.entitlements import Bi, Db, Fmw
from inventory.licenses import License
from inventory.products import ProductName
from licensing.mappings import ENTITLEMENT_MAPPING, ORACLE
from licensing.reports.required_licenses import PRODUCT_CATEGORIZATION

# %%
# SCO Report
ENTITLEMENT_ENUMS = (Db, Fmw, Bi)
DATABASE_EDITION_PRODUCTS = (License.DB_EE, License.DB_SE, License.DB_SE1, License.DB_SE2, License.DB_PE, License.DB_XE)

ENTITLEMENTS = [
    {
        'sco_product_type': f'{enum_class.__name__}.{member.name}',
        'sco_product_group': member.product_group,
        'sco_product_category': member.product_category,
        'sco_product_name': member.product_name,
    }
    for enum_class in ENTITLEMENT_ENUMS
    for member in enum_class
]

# Required Licenses Report
LICENSES = [
    {
        'rl_product_type': f'License.{license.name}',
        'rl_product_category_group': PRODUCT_CATEGORIZATION.get(license.full_name, {}).get('category', ''),
        'rl_product_sub_category': PRODUCT_CATEGORIZATION.get(license.full_name, {}).get('sub-category', ''),
        'rl_product_name': license.full_name.title() if license.full_name else None,
        'rl_product_edition': (
            ' '.join(re.sub(r'\bDatabase\b|\bEdition\b', '', license.edition, flags=re.IGNORECASE).split())
            if license in DATABASE_EDITION_PRODUCTS
            else license.edition.title()
            if license.edition
            else 'n/a'
        ),
    }
    for license in License
]

PRODUCTS = [
    {
        'rl_product_type': f'ProductName.{product.name}',
        'rl_product_category_group': PRODUCT_CATEGORIZATION.get(product.value, {}).get('category', ''),
        'rl_product_sub_category': PRODUCT_CATEGORIZATION.get(product.value, {}).get('sub-category', ''),
        'rl_product_name': product.value.title() if product.value else None,
        'rl_product_edition': 'n/a',
    }
    for product in ProductName
]


# %%
# Combine them to provide a comprehensive product mapping across all reports
# Full outer join on normalized product name: sco_product_name <-> rl_product_name
def normalize(name: str | None) -> str:
    return name.strip().lower() if name else ''


def normalize_for_matching(name: str | None) -> str:
    if not name:
        return ''
    s = name.strip().lower()
    # Strip "for Oracle/Sun ..." suffix (e.g. "Cloud Management Pack for Oracle Database" -> "Cloud Management Pack")
    s = re.sub(r'\s+for\s+(oracle|sun)\b.*$', '', s)
    # Strip edition qualifier at end (e.g. "WebLogic Server Enterprise Edition" -> "WebLogic Server")
    s = re.sub(
        r'\s+(enterprise|grid|standard|concurrent|transactional|high availability)\s*(edition|data store|one)?\s*$',
        '',
        s,
    )
    return s.strip()


RL_ENTRIES = LICENSES + PRODUCTS
rl_by_name: dict[str, dict] = {normalize(e['rl_product_name']): e for e in RL_ENTRIES if e['rl_product_name']}
# Combined name+edition key: handles licenses where multiple variants share the same full_name
# e.g. DB_EE -> 'database enterprise', DB_SE -> 'database standard', etc.
rl_by_name_edition: dict[str, dict] = {
    normalize(e['rl_product_name'] + ' ' + e['rl_product_edition']): e
    for e in RL_ENTRIES
    if e.get('rl_product_name') and e.get('rl_product_edition') and e['rl_product_edition'] != 'n/a'
}
rl_by_fuzzy_name: dict[str, dict] = {
    normalize_for_matching(e['rl_product_name']): e for e in RL_ENTRIES if e['rl_product_name']
}

# Use ENTITLEMENT_MAPPING via LICENSES/PRODUCTS to get existing mappings
# This is a bit awkward, but the data is structured in a way that makes getting this more complex than it should be.
rl_by_entitlement: dict[str, dict] = {}
for rl_entry in LICENSES:
    license_member = License[rl_entry['rl_product_type'].removeprefix('License.')]
    entitlement_member = ENTITLEMENT_MAPPING.get((ORACLE, *license_member.value))
    if entitlement_member is not None:
        sco_key = f'{type(entitlement_member).__name__}.{entitlement_member.name}'
        rl_by_entitlement.setdefault(sco_key, rl_entry)
for rl_entry in PRODUCTS:
    product_member = ProductName[rl_entry['rl_product_type'].removeprefix('ProductName.')]
    entitlement_member = ENTITLEMENT_MAPPING.get((ORACLE, product_member.value, None))
    if entitlement_member is not None:
        sco_key = f'{type(entitlement_member).__name__}.{entitlement_member.name}'
        rl_by_entitlement.setdefault(sco_key, rl_entry)

RL_NONE = {
    'rl_product_type': None,
    'rl_product_category_group': None,
    'rl_product_sub_category': None,
    'rl_product_name': None,
    'rl_product_edition': None,
}

matched_rl_keys: set[str] = set()
complete_mapping: list[dict] = []

# Match every Entitlement to a license/product name entry
for sco in ENTITLEMENTS:
    key = normalize(sco['sco_product_name'])
    # Strip only the word 'Edition' to form a name+edition combined key
    # e.g. 'Database Enterprise Edition' -> 'database enterprise' matches DB_EE
    edition_combined_key = normalize(re.sub(r'\bEdition\b', '', sco['sco_product_name'], flags=re.IGNORECASE))
    fuzzy_key = normalize_for_matching(sco['sco_product_name'])
    rl = (
        rl_by_entitlement.get(sco['sco_product_type'])  # Prioritize existing mappings via ENTITLEMENT_MAPPING
        or rl_by_name.get(key)
        or rl_by_name_edition.get(edition_combined_key)
        or rl_by_fuzzy_name.get(fuzzy_key)
    )
    if rl:
        matched_rl_keys.add(normalize(rl['rl_product_name']))
        complete_mapping.append({**sco, **rl})
    else:
        complete_mapping.append({**sco, **RL_NONE})

PRODUCT_MAPPING = complete_mapping
