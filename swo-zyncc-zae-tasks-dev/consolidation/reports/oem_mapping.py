# %%
from first import first
from zae_data_models import infrastructure, oracle_db, provided

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~5_oem_mapping.xlsx']

# %%
OEM_SOURCES = {
    oracle_db.MgmtLicensedTargets,
    oracle_db.MgmtTarget,
    oracle_db.MgmtTargets,
    oracle_db.MgmtLicenseDefinitions,
    oracle_db.MgmtLicenseConfirmation,
    # This is added as a source during transformations of the above,
    # if also found in that provided data. That does not mean it was correctly mapped/consolidated
    provided.OemMapping,
}

path_to_machine = paths.ConsolidatedDbInstance.to_abstract_machine
path_to_raw_data = paths.TO_RAW_DATA


# %%
def group_instances(db_instances):
    oem_instances = []
    non_oem_instances = []

    for db_instance in db_instances:
        source_models = {source.__class__ for source in db_instance._related[path_to_raw_data]}

        # Instance only seen through OEM sources, these need to be matched
        only_oem = OEM_SOURCES.issuperset(source_models)

        # Instance only seen through non-OEM sources, these can be possible matches
        no_oem = not OEM_SOURCES.intersection(source_models)

        if only_oem:
            oem_instances.append(db_instance)
        elif no_oem:
            non_oem_instances.append(db_instance)
        # else: already correctly matched/consolidated

    return oem_instances, non_oem_instances


# %%
def is_match(oem_instance, non_oem_instance):
    """Check if two instances can be a match based on name and related machine."""
    if non_oem_instance.name not in oem_instance.name:
        return False

    non_oem_machine = first(non_oem_instance._related[path_to_machine])
    oem_machine = first(oem_instance._related[path_to_machine])

    if not non_oem_machine or not oem_machine:
        # No machines to compare
        return False

    if non_oem_machine.name and oem_machine.name:
        return non_oem_machine.name in oem_machine.name
    elif non_oem_machine.ip_address and oem_machine.ip_address:
        return non_oem_machine.ip_address == oem_machine.ip_address
    else:
        return False


# %%
def make_matches(oem_instances, non_oem_instances):
    """Find which non-OEM instances are likely the same as an instance referenced by OEM."""
    return {
        oem_instance: [
            non_oem_instance for non_oem_instance in non_oem_instances if is_match(oem_instance, non_oem_instance)
        ]
        for oem_instance in oem_instances
    }


# %%
def get_domain_name(machine, oem_instance):
    if not machine or (not machine.name and machine.ip_address):
        return None

    raw_sources = oem_instance._related[path_to_raw_data]
    oem_source_models = OEM_SOURCES.difference({oracle_db.MgmtLicenseDefinitions, oracle_db.MgmtLicenseConfirmation})
    oem_raw_source = next(source for source in raw_sources if source.__class__ in oem_source_models)
    return oem_raw_source.host_name.partition('.')[2]


# %%
def get_instance_data(non_oem_instance, oem_instance):
    machine = first(non_oem_instance._related[path_to_machine])

    return {
        'data': [
            ReportField('Machine name', machine, get_machine_name_field(machine)),
            ReportField('Domain', value=get_domain_name(machine, oem_instance)),
            ReportField('Instance', non_oem_instance, 'name'),
        ],
    }


# %%
def get_oem_instance_data(oem_instance, non_oem_instances):
    machine = first(oem_instance._related[path_to_machine])

    return {
        'data': [
            ReportField('OEM Machine name', machine, get_machine_name_field(machine)),
            ReportField('OEM Domain', value=get_domain_name(machine, oem_instance)),
            ReportField('OEM Instance', oem_instance, 'name'),
            ReportField('OEM Instance reliability', oem_instance, '_reliability'),
        ],
        'children': [get_instance_data(non_oem_instance, oem_instance) for non_oem_instance in non_oem_instances],
    }


# %%
def get_oem_mapping_view():
    db_instances = db.filter(
        infrastructure.ConsolidatedDbInstance,
        name__ne=None,
        select_related=[
            path_to_machine,
            path_to_raw_data,
        ],
    )

    oem_instances, non_oem_instances = group_instances(db_instances)
    matched_instances = make_matches(oem_instances, non_oem_instances)

    header = [
        ReportField('OEM Machine name'),
        ReportField('OEM Domain'),
        ReportField('OEM Instance'),
        ReportField('OEM Instance reliability'),
        ReportField('Keep OEM Instance'),
        ReportField('Machine name'),
        ReportField('Domain'),
        ReportField('Instance'),
    ]
    lines = [
        get_oem_instance_data(oem_instance, non_oem_instances)
        for oem_instance, non_oem_instances in matched_instances.items()
    ]

    return {'header': header, 'data': lines}


# %%
def generate_oem_mapping_report():
    with ExcelReport('5_oem_mapping.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_oem_mapping_view(),
            name='OEM Mapping',
        )


# %%
def run(*args):
    generate_oem_mapping_report()
    return {'file~5_oem_mapping.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
