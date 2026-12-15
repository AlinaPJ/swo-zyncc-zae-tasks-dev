# %%
from zae_data_models.infrastructure import SoftwareComponentType

from inventory.features import OemFeatureName
from transformations.utils import IGNORED, VALID

PACK_LABELS = {
    'cloud_db_mgmt_pack': {'name': OemFeatureName.CLOUD_MANAGEMENT_PACK_FOR_ORACLE_DATABASE_FROM_OEM.value},
    'cloud_mw_mgmt_pack': {'name': OemFeatureName.CLOUD_MANAGEMENT_PACK_FOR_ORACLE_DATABASE_FROM_OEM.value},
    'db_chgmgt': {'name': OemFeatureName.CHANGE_MANAGEMENT_PACK_FROM_OEM.value},
    'db_config': {'name': OemFeatureName.CONFIGURATION_MANAGEMENT_PACK_FROM_OEM.value},
    'db_diag': {'name': OemFeatureName.DIAGNOSTICS_PACK_FROM_OEM.value},
    'db_lifecycle_mgmt': {'name': OemFeatureName.DATABASE_LIFECYCLE_MANAGEMENT_PACK_FROM_OEM.value},
    'db_mas': {'name': OemFeatureName.DATA_MASKING_AND_SUBSETTING_PACK_FROM_OEM.value},
    'db_sadm': {'name': OemFeatureName.DATA_MASKING_AND_SUBSETTING_PACK_FROM_OEM.value},
    'db_tdm': {'name': OemFeatureName.TEST_DATA_MANAGEMENT_PACK_FROM_OEM.value},
    'db_tuning': {'name': OemFeatureName.TUNING_PACK_FROM_OEM.value},
    'provisioning': {'name': OemFeatureName.PROVISIONING_AND_PATCH_AUTOMATION_PACK_FROM_OEM.value},
}

PARTITION_SCENARIOS = {
    'cluster': IGNORED,
    'function': IGNORED,
    'index partition': True,
    'index subpartition': True,
    'index': IGNORED,
    'lob partition': True,
    'lob subpartition': True,
    'package body': IGNORED,
    'package': IGNORED,
    'partitioned_segments': IGNORED,
    'procedure': IGNORED,
    'sequence': IGNORED,
    'table partition': True,
    'table subpartition': True,
    'table': IGNORED,
    'trigger': IGNORED,
    'type body': IGNORED,
    'type': IGNORED,
    'view': IGNORED,
}

RECYCLE_BIN_OBJECT_TYPES = {
    'index composite partition': VALID,
    'index partition': VALID,
    'index': IGNORED,
    'lob composite partition': VALID,
    'lob index': IGNORED,
    'lob partition': VALID,
    'lob': IGNORED,
    'table composite partition': VALID,
    'table partition': VALID,
    'table': IGNORED,
}

ORACLE_DATABASE = {
    'name': 'database',
    'publisher': 'oracle',
    'type': SoftwareComponentType.DATABASE,
}

# This lookup table is populated through the documentation on 'default realms' for the encountered oracle database version
DBA_DV_REALMS = {
    'database vault account management realm': {**ORACLE_DATABASE},
    'database vault account management': {**ORACLE_DATABASE},
    'oracle audit': {**ORACLE_DATABASE},
    'oracle database vault realm': {**ORACLE_DATABASE},
    'oracle database vault': {**ORACLE_DATABASE},
    'oracle default component protection realm': {**ORACLE_DATABASE},
    'oracle default schema protection realm': {**ORACLE_DATABASE},
    'oracle enterprise manager realm': {'publisher': 'oracle', 'name': 'enterprise manager', 'type': SoftwareComponentType.OTHER},
    'oracle enterprise manager': {'publisher': 'oracle', 'name': 'enterprise manager', 'type': SoftwareComponentType.OTHER},
    'oracle goldengate protection realm': {**ORACLE_DATABASE},
    'oracle label security': {**ORACLE_DATABASE},
    'oracle system privilege and role management realm': {**ORACLE_DATABASE},
}

LOB_DEDUPLICATION = {
    'lob': VALID,
    'no': IGNORED,
    'none': IGNORED,
}

LOB_COMPRESSION = {
    'high': VALID,
    'low': VALID,
    'medium': VALID,
    'no': IGNORED,
    'none': IGNORED,
}

TABLE_COMPRESSION = {
    'advanced': VALID,
    'archive high': IGNORED,
    'for all operations': VALID,
    'oltp': VALID,
    'query low row level locking': IGNORED,
}

INDEX_COMPRESSION = {
    'advanced high': VALID,
    'advanced low': VALID,
    'disabled': IGNORED,
    'prefix': IGNORED,
}
