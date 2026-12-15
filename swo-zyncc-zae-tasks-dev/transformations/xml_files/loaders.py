# %%
from zae_data_models import infrastructure, relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders, base_transformers, lookup_tables


def weblogic_domain(merged_data, data_by_field, raw_data_model, db_handler=db):
    weblogic_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='weblogic server',
        type=SoftwareComponentType.MIDDLEWARE,
        **data_by_field['./wl_dom:domain-version/text()'],
    )
    base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)

    wbl_domain = infrastructure.WblDomain(**data_by_field['./wl_dom:name/text()'])
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.Has(),
        wbl_domain,
        db_handler=db_handler,
    )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    try:
        domain_software = base_transformers.lookup(
            data_by_field['./wl_dom:name/text()']['name'],
            raw_data_model,
            table=lookup_tables.fmw.domains.WEBLOGIC_DOMAINS,
        )
    except KeyError:
        pass
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=30,
            **domain_software,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_domain,
            db_handler=db_handler,
        )


def weblogic_domain_no_version(merged_data, data_by_field, raw_data_model, db_handler=db):
    weblogic_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='weblogic server',
        type=SoftwareComponentType.MIDDLEWARE,
    )
    base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)

    wbl_domain = infrastructure.WblDomain(**data_by_field['./wl_dom:name/text()'])
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.Has(),
        wbl_domain,
        db_handler=db_handler,
    )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    try:
        domain_software = base_transformers.lookup(
            data_by_field['./wl_dom:name/text()']['name'],
            raw_data_model,
            table=lookup_tables.fmw.domains.WEBLOGIC_DOMAINS,
        )
    except KeyError:
        pass
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=30,
            **domain_software,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_domain,
            db_handler=db_handler,
        )


def weblogic_domain_v8(merged_data, data_by_field, raw_data_model, db_handler=db):
    weblogic_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='weblogic server',
        type=SoftwareComponentType.MIDDLEWARE,
        **data_by_field['.'],
    )
    base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)

    wbl_domain = infrastructure.WblDomain(**data_by_field['./@Name'])
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.Has(),
        wbl_domain,
        db_handler=db_handler,
    )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    try:
        domain_software = base_transformers.lookup(
            data_by_field['./@Name']['name'],
            raw_data_model,
            table=lookup_tables.fmw.domains.WEBLOGIC_DOMAINS,
        )
    except KeyError:
        pass
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=30,
            **domain_software,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_domain,
            db_handler=db_handler,
        )


def weblogic_admin_server(merged_data, data_by_field, raw_data_model, db_handler=db):
    wbl_instance = infrastructure.WblInstance(
        role='admin',
        **merged_data,
    )
    base_loaders.store_transformed_model(wbl_instance, raw_data_model, db_handler=db_handler)


def weblogic_server(merged_data, data_by_field, raw_data_model, db_handler=db):
    wbl_instance = infrastructure.WblInstance(
        name=merged_data['name'],
    )
    base_loaders.store_transformed_model(wbl_instance, raw_data_model, db_handler=db_handler)

    # This should be consolidated with the WblDomain created from weblogic_domain from the same file
    wbl_domain = infrastructure.WblDomain(_reliability=0)
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(wbl_domain, relations.Includes(), wbl_instance, db_handler=db_handler)

    machine = data_by_field['.']['machine']
    cluster = data_by_field['.']['cluster']

    if machine:
        abstract_machine = infrastructure.AbstractMachine(
            _reliability=30,
            **machine,
        )
        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

        weblogic_server_component = infrastructure.SoftwareComponent(
            publisher='oracle',
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
        )
        base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            weblogic_server_component,
            relations.Has(),
            wbl_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            weblogic_server_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )

    if cluster:
        wbl_cluster = infrastructure.WblCluster(name=cluster)
        base_loaders.store_transformed_model(wbl_cluster, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            wbl_instance,
            relations.IsPartOf(),
            wbl_cluster,
            db_handler=db_handler,
        )


def weblogic_server_v8(merged_data, data_by_field, raw_data_model, db_handler=db):
    wbl_instance = infrastructure.WblInstance(
        name=merged_data['name'],
        **data_by_field['./.'],
    )
    base_loaders.store_transformed_model(wbl_instance, raw_data_model, db_handler=db_handler)

    # This should be consolidated with the WblDomain created from weblogic_domain from the same file
    wbl_domain = infrastructure.WblDomain(_reliability=0)
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(wbl_domain, relations.Includes(), wbl_instance, db_handler=db_handler)

    machine = data_by_field['.']['machine']
    cluster = data_by_field['.']['cluster']

    if machine:
        abstract_machine = infrastructure.AbstractMachine(
            _reliability=30,
            **machine,
        )
        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

        weblogic_server_component = infrastructure.SoftwareComponent(
            _reliability=30,
            publisher='oracle',
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            **data_by_field['./.'],
        )
        base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            weblogic_server_component,
            relations.Has(),
            wbl_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            weblogic_server_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )

    if cluster:
        wbl_cluster = infrastructure.WblCluster(name=cluster)
        base_loaders.store_transformed_model(wbl_cluster, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            wbl_instance,
            relations.IsPartOf(),
            wbl_cluster,
            db_handler=db_handler,
        )


def weblogic_cluster(merged_data, data_by_field, raw_data_model, name_field, db_handler=db):
    weblogic_server_clustering = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='weblogic server clustering',
        type=SoftwareComponentType.MIDDLEWARE,
        # TODO: Extract this from the weblogic_domain element
        # version=merged_data['version'],
    )
    base_loaders.store_transformed_model(weblogic_server_clustering, raw_data_model, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_clustering,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    cluster = infrastructure.WblCluster(
        **data_by_field[name_field],
    )
    base_loaders.store_transformed_model(cluster, raw_data_model, db_handler=db_handler)

    # This should be consolidated with the WblDomain created from weblogic_domain from the same file
    domain = infrastructure.WblDomain(_reliability=0)
    base_loaders.store_transformed_model(domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(domain, relations.Includes(), cluster, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_clustering,
        relations.IsAllocatedTo(),
        domain,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        weblogic_server_clustering,
        relations.IsAllocatedTo(),
        cluster,
        db_handler=db_handler,
    )

    try:
        cluster_software = base_transformers.lookup(
            data_by_field[name_field]['name'],
            raw_data_model,
            table=lookup_tables.fmw.clusters.WEBLOGIC_CLUSTERS,
        )
    except KeyError:
        pass
    else:
        software_component = infrastructure.SoftwareComponent(**cluster_software)
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            cluster,
            db_handler=db_handler,
        )
        domain = infrastructure.WblDomain(_reliability=0)
        base_loaders.store_transformed_model(domain, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            domain,
            db_handler=db_handler,
        )


def weblogic_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        _reliability=30,
        **data_by_field['./@name'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)


def weblogic_product(merged_data, data_by_field, raw_data_model, db_handler=db):
    # the below code links the software component to the host abstract machine from within the registry.xml file
    host_software_component = base_loaders.store_transformed_data(
        data_by_field['.'],
        data_by_field,
        raw_data_model,
        infrastructure.SoftwareComponent,
        db_handler=db_handler,
    )

    host_abstract_machine = infrastructure.AbstractMachine(
        _reliability=30,
        **data_by_field['../@name'],
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )

    # the below code links the same software component to the abstract machine where the registry.xml file is located
    software_component = base_loaders.store_transformed_data(
        data_by_field['.'],
        data_by_field,
        raw_data_model,
        infrastructure.SoftwareComponent,
        db_handler=db_handler,
    )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )


def weblogic_nested_component(merged_data, data_by_field, raw_data_model, db_handler=db):
    base_loaders.store_transformed_data(
        merged_data,
        data_by_field,
        raw_data_model,
        infrastructure.SoftwareComponent,
        db_handler=db_handler,
        tos=[
            (relations.IsOn, infrastructure.AbstractMachine),
        ],
    )
    # TODO: create isPartOf relation to parent software component when this becomes relevant


def weblogic_app_deployment(merged_data, data_by_field, raw_data_model, name_field, db_handler=db):
    software_component = infrastructure.SoftwareComponent(**data_by_field[name_field])
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    # Connect the software component to its identified targets, if there are any.
    targets = data_by_field['.']
    for cluster in targets['clusters']:
        wbl_cluster = infrastructure.WblCluster(name=cluster)
        base_loaders.store_transformed_model(wbl_cluster, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_cluster,
            db_handler=db_handler,
        )

    for server in targets['servers']:
        wbl_instance = infrastructure.WblInstance(name=server)
        base_loaders.store_transformed_model(wbl_instance, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_instance,
            db_handler=db_handler,
        )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    domain = infrastructure.WblDomain(_reliability=0)
    base_loaders.store_transformed_model(domain, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsAllocatedTo(),
        domain,
        db_handler=db_handler,
    )


def weblogic_subapp_deployment(merged_data, data_by_field, raw_data_model, db_handler=db):
    software_component = infrastructure.SoftwareComponent(**data_by_field['./wl_dom:name/text()'])
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    # Connect the software component to its identified targets, if there are any.
    targets = data_by_field['.']
    for cluster in targets['clusters']:
        wbl_cluster = infrastructure.WblCluster(name=cluster)
        base_loaders.store_transformed_model(wbl_cluster, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_cluster,
            db_handler=db_handler,
        )

    for server in targets['servers']:
        wbl_instance = infrastructure.WblInstance(name=server)
        base_loaders.store_transformed_model(wbl_instance, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_instance,
            db_handler=db_handler,
        )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )


def weblogic_domain_from_domain_registry(merged_data, data_by_field, raw_data_model, db_handler=db):
    wbl_domain = infrastructure.WblDomain(**data_by_field['./@location'])
    base_loaders.store_transformed_model(wbl_domain, raw_data_model, db_handler=db_handler)

    weblogic_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='weblogic server',
        type=SoftwareComponentType.MIDDLEWARE,
        # version=merged_data['version'],
    )
    base_loaders.store_transformed_model(weblogic_server_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.Has(),
        wbl_domain,
        db_handler=db_handler,
    )

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        weblogic_server_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    try:
        domain_software = base_transformers.lookup(
            data_by_field['./@location']['name'],
            raw_data_model,
            table=lookup_tables.fmw.domains.WEBLOGIC_DOMAINS,
        )
    except KeyError:
        pass
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=30,
            **domain_software,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsAllocatedTo(),
            wbl_domain,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )


def weblogic_software(merged_data, data_by_field, raw_data_model, db_handler=db):
    software_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        type=SoftwareComponentType.MIDDLEWARE,
        **merged_data,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )


def store_ias_instance(merged_data, data_by_field, raw_data_model, db_handler=db):
    software_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='opmn server instance',
        type=SoftwareComponentType.MIDDLEWARE,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    # Try to get the name attribute, None if it is not there.
    name = {'name': data_by_field['.']['instance'].get('name')}

    ias_instance = infrastructure.IasInstance(**data_by_field['./@id'], **name)
    base_loaders.store_transformed_model(ias_instance, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), ias_instance, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )


def store_ias_components(merged_data, data_by_field, raw_data_model, db_handler=db):
    ias_instance = infrastructure.IasInstance(_reliability=0)
    base_loaders.store_transformed_model(ias_instance, raw_data_model, db_handler=db_handler)

    for software in data_by_field['.']['software']:
        software_component = base_loaders.store_software_and_related(
            software,
            None,
            raw_data_model,
            db_handler=db_handler,
        )
        if software_component:
            base_loaders.save_relation_if_models_exist(
                software_component,
                relations.IsAllocatedTo(),
                ias_instance,
                db_handler=db_handler,
            )


def weblogic_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Create AbstractMachine(s) from transformed WebLogic machine data."""
    machines = data_by_field.get('.', {}).get('machines', [])

    for machine in machines:
        abstract_machine = infrastructure.AbstractMachine(**machine)
        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
