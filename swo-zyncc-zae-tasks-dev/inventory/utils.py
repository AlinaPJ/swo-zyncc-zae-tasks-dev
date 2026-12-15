# %%
import functools

from enum import Enum


@functools.total_ordering
class StrOrderedEnum(Enum):
    """Allow ordering of members based on the name of the Enum and member name."""

    def __lt__(self, other):
        if isinstance(other, StrOrderedEnum):
            return str(self) < str(other)
        elif isinstance(other, str):
            return str(self) < other

        return NotImplemented


MIDDLEWARE_PREFIXES = (
    'debug_Collection-',
    'mwCollection-',
    'Collection-',
    'LMSCollection-',
)
MIDDLEWARE_SUFFIXES = (
    '_FMW.tar',
    '_mask',
    '_masked',
    '-masked',
    '_odi',
    '_obi',
    '_all',
    '_all_DEV',
    '_all_PrePROD',
    '_all_Prod',
    '_all_UAT1',
    '_all_UAT2',
    '_all_zip',
    '_oas',
    '_wls',
    '_EBS',
    '_OAS',
    '_OAS_DEV',
    '_OAS_PrePROD1',
    '_OAS_PrePROD2',
    '_OAS_PROD1',
    '_OAS_PROD2',
    '_OAS_UAT1',
    '_OAS_UAT2',
    '_SOA',
    '_WLS',
    '_WLSNUP',
    '_CPU',
    '_DB',
    '_FMW',
    '_Java',
    '_WLSBasic',
    '_WLS_SOA_OAS',
    '_Tuxedo',
    '_uncompress',
)


def extract_machine_name_from_evidence_set(evidence_set):
    machine_name = (
        evidence_set.name
        .removesuffix('-cpuq.txt')
        .removesuffix('-ct_cpuq.txt')
        .removesuffix('-lms_cpuq.txt')
        .removesuffix('-glas_cpuq.txt')
        .removesuffix('.tar')
    )

    for prefix in MIDDLEWARE_PREFIXES:
        machine_name = machine_name.removeprefix(prefix)

    for suffix in MIDDLEWARE_SUFFIXES:
        machine_name = machine_name.removesuffix(suffix)

    return machine_name


def get_machine_name_field(machine):
    if machine:
        for field in ['name', 'vm_name', 'ip_address', 'uuid']:
            if getattr(machine, field) is not None or field in getattr(machine, '_conflicts', []):
                # The field either has a value or is empty because of unresolved conflicts
                return field

    return 'name'
