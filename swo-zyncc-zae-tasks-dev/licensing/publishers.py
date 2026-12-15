from enum import StrEnum, unique


@unique
class Publisher(StrEnum):
    MICROSOFT = 'Microsoft'
    VMWARE = 'VMware'
    ORACLE = 'Oracle'
