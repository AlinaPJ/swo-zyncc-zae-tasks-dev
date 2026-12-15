from zae_data_models import infrastructure

from licensing.publishers import Publisher


def _get_oracle_defaults(model):
    match model:
        case infrastructure.ConsolidatedSoftwareComponent(name='ldom manager'):
            return {
                'version': '2.0',
            }
        case infrastructure.ConsolidatedSoftwareComponent(publisher='vmware'):
            return {
                'version': '6.0',
            }
        case _:
            return {}


PUBLISHER_DEFAULT_HANDLERS = {
    # None publishers don't have specific defaults, keeping oracle as fallback for clarity
    Publisher.MICROSOFT: None,
    Publisher.ORACLE: _get_oracle_defaults,
    Publisher.VMWARE: None,
}


def get_publisher_specific_defaults(model, publisher):
    if publisher not in PUBLISHER_DEFAULT_HANDLERS:
        return {}

    default_handler = PUBLISHER_DEFAULT_HANDLERS[publisher]
    if default_handler is None:
        default_handler = _get_oracle_defaults

    return default_handler(model)


def get_minimum_cores(sheet_name=None, number_of_cpus=None, publisher=None):
    """This function returns the minimum number of physical cores required for a given sheet name and publisher.

    For Microsoft, the minimum number of physical cores applicable to PHYSICAL servers only are:
        - for Windows Server - 16 cores per server and 8 cores per CPU
            e.g. for a 1 CPU machine, the minimum number of cores is 16
                 for a 2 CPU machine, the minimum number of cores is 16
                 for a 4 CPU machines, the minimum number of cores is 32
        - for SQL Server - 4 cores/ CPU per machine
            e.g. for a 1 CPU machine, the minimum number of cores is 4
                 for a 2 CPU machine, the minimum number of cores is 8
                 for a 4 CPU machine, the minimum number of cores is 16

    Agreement is to default to 16 if number of CPUs is not provided, for both SQL Server and Windows Server.
    """
    if publisher == Publisher.MICROSOFT:
        if sheet_name == 'SQL Server':
            if number_of_cpus is not None:
                return 4 * number_of_cpus
            return 16
        if sheet_name == 'Windows Server':
            if number_of_cpus is not None:
                if number_of_cpus == 1:
                    return 16
                else:
                    return 8 * number_of_cpus
            return 16
    return 0
