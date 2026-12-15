# %%
from functools import partial
from typing import NamedTuple

from raw_data_loading import xml_utils
from raw_data_loading.middleware.config import xpaths as config_xpaths
from transformations import base_transformers, base_validators, exceptions, lookup_tables


class Key(NamedTuple):
    name: str
    version: str


def lookup_product_with_release_version(value, raw_data_model, table):
    """Combine name with a join of the release level fields for a lookup.

    Value is a product element containing a release element.

    Combine the level attributes of the release:
    i.e. {level}.{ServicePackLevel}.{PatchLevel}

    """
    name = xml_utils.perform_xpath(value, './@name')[0] if xml_utils.perform_xpath(value, './@name') else ''

    release = xml_utils.perform_xpath(value, './release')[0]
    fields = ['level', 'ServicePackLevel', 'PatchLevel']
    version = '.'.join(release.get(attribute) for attribute in fields if attribute in release.attrib)

    key = Key(
        base_validators.make_lookup_key(name),
        base_validators.make_lookup_key(version),
    )

    return base_transformers.perform_tuple_lookup(key, table)


def lookup_distribution_feature_component(value, raw_data_model, table):
    """Concat the distribution_feature_component elements and transform it with a lookup table.

    e.g.: 'weblogic serverciecfg_wls_shared_externaloracle.fmwconfig.common.wls.shared.external'

    TODO: use tuples for lookup instead a concatenated string.

    """
    feature = value.getparent().getparent()
    distribution = feature.getparent().getparent()
    lookup_value = f'{distribution.get("name")}{feature.get("name")}{value.get("name")}'

    return base_transformers.lookup(lookup_value, raw_data_model, table)


def find_deployment_targets_by_type(value, raw_data_model):
    servers = []
    clusters = []

    targets = xml_utils.perform_xpath(value, './wl_dom:target/text()')

    if targets:
        target_names = targets[0].split(',')

        for target_name in target_names:
            if target_name:
                if any(
                    xml_utils.perform_xpath(
                        value,
                        f"{domain}{config_xpaths.SERVER_DOMAIN}/wl_dom:name[text() = '{target_name}']",
                    )
                    for domain in [config_xpaths.DOMAIN, config_xpaths.DOMAIN_NO_VERSION]
                ):
                    servers.append(target_name)
                elif any(
                    xml_utils.perform_xpath(
                        value,
                        f"{domain}{config_xpaths.CLUSTER_DOMAIN}/wl_dom:name[text() = '{target_name}']",
                    )
                    for domain in [config_xpaths.DOMAIN, config_xpaths.DOMAIN_NO_VERSION]
                ):
                    clusters.append(target_name)
                else:
                    # TODO: Complain that we did not find the target
                    pass

    return {
        'servers': servers,
        'clusters': clusters,
    }


def find_deployment_targets_by_type_v8(value, raw_data_model):
    servers = []
    clusters = []

    targets = ','.join(
        [
            *xml_utils.perform_xpath(value, './@StagedTargets'),
            *xml_utils.perform_xpath(value, './ConnectorComponent/@Targets'),
            *xml_utils.perform_xpath(value, './EJBComponent/@Targets'),
            *xml_utils.perform_xpath(value, './JDBCPoolComponent/@Targets'),
            *xml_utils.perform_xpath(value, './WebAppComponent/@Targets'),
            *xml_utils.perform_xpath(value, './WebServiceComponent/@Targets'),
        ],
    )

    if targets:
        target_names = targets.split(',')

        for target_name in target_names:
            if target_name:
                if xml_utils.perform_xpath(value, f"{config_xpaths.SERVER_v8}[@Name = '{target_name}']"):
                    servers.append(target_name)
                elif xml_utils.perform_xpath(value, f"{config_xpaths.CLUSTER_v8}[@Name = '{target_name}']"):
                    clusters.append(target_name)
                else:
                    # TODO: Complain that we did not find the target
                    pass

    return {
        'servers': servers,
        'clusters': clusters,
    }


def find_machine_and_cluster(value, raw_data_model, machine_xpath, cluster_xpath):
    try:
        machine_name = xml_utils.perform_xpath(value, machine_xpath)[0]
        machine = base_transformers.process_host_name(machine_name, raw_data_model)
    except IndexError:
        machine = None

    try:
        cluster = xml_utils.perform_xpath(value, cluster_xpath)[0]
    except IndexError:
        cluster = None

    return {
        'machine': machine,
        'cluster': cluster,
    }


def find_weblogic_server_version(value, raw_data_model, version_xpath):
    try:
        version_value = xml_utils.perform_xpath(value, version_xpath)[0]
        weblogic_version = base_transformers.lookup(
            version_value,
            raw_data_model,
            table=lookup_tables.fmw.versions.weblogic.VERSIONS,
        )
    except (KeyError, IndexError):
        # Either xpath did not find anything or value is not in lookup table
        return {}

    return weblogic_version


def extract_domain(value, raw_data_model):
    """Get the last part of the (unix or windows) path."""
    # Remove trailing slashes
    domain_path = value.rstrip('/\\')

    if '/' in domain_path:
        return {'name': domain_path.rpartition('/')[2]}
    elif '\\' in domain_path:
        return {'name': domain_path.rpartition('\\')[2]}
    else:
        raise exceptions.TransformerError(f"Unable to extract domain from '{value}'")


def extract_ias_component_data(value, raw_data_model):
    lookup = partial(
        base_transformers.lookup_tuple_xpaths,
        raw_data_model=raw_data_model,
        table=lookup_tables.fmw.opmn.IAS_COMPONENTS,
    )

    process_types = xml_utils.perform_xpath(value, './ias:process-type')

    if process_types:
        software = [
            lookup(
                process_type,
                fields=[
                    '../@id',
                    '../@type',
                    './@id',
                    './@module-id',
                    './ias:process-set/@id',
                ],
            )
            for process_type in process_types
        ]
    else:
        # Fall back to using only the component information if there are no process_types
        software = [
            lookup(
                value,
                fields=[
                    './@id',
                    './@type',
                    # The remaining fields should not exist
                    './@thisdoesnotexist',
                    './@thisdoesnotexist',
                    './@thisdoesnotexist',
                ],
            ),
        ]

    return {
        'software': software,
    }


def process_weblogic_machine(element, raw_data_model):
    """Transform WebLogic machine element into AbstractMachine data."""
    # Extract machine name
    try:
        machine_name = xml_utils.perform_xpath(element, './wl_dom:name/text()')[0]
    except IndexError:
        return {'machines': []}

    # Extract listen-address
    try:
        listen_address = xml_utils.perform_xpath(element, './wl_dom:node-manager/wl_dom:listen-address/text()')[0]
    except IndexError:
        listen_address = None

    # Build machine list based on listen-address type
    machines = [{'name': machine_name.lower(), '_reliability': 60}]

    if listen_address and not listen_address.startswith('Ip Address or port masked'):
        try:
            base_validators.is_ipaddress(listen_address, raw_data_model, allow_none=False)
            machines[0]['ip_address'] = listen_address
        except exceptions.ValidationError:
            listen_data = base_transformers.process_host_name(listen_address, raw_data_model, allow_none=False)
            machines.append({**listen_data, '_reliability': 60})

    return {'machines': machines}
