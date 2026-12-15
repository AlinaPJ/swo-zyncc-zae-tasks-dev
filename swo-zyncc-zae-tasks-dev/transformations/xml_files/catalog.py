# %%
from functools import partial

from zae_data_models import infrastructure, relations

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.xml_files import loaders, transformers, validators

TRANSFORMATIONS = [
    # config.xml
    {
        'name': 'WblDomain and SoftwareComponent from config.xml',
        'code': 'weblogic_domain',
        'validators': {
            './wl_dom:domain-version/text()': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.fmw.versions.weblogic.VERSIONS,
                table_name='fmw.versions.weblogic.VERSIONS',
            ),
        },
        'transformers': {
            './wl_dom:domain-version/text()': partial(
                base_transformers.lookup,
                table=lookup_tables.fmw.versions.weblogic.VERSIONS,
            ),
            './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.weblogic_domain,
    },
    {
        'name': 'WblDomain with no version and SoftwareComponent from config.xml',
        'code': 'weblogic_domain_no_version',
        'transformers': {
            './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.weblogic_domain_no_version,
    },
    {
        'name': 'WblInstance (Admin) from config.xml',
        'code': 'weblogic_admin_server',
        'transformers': {
            './text()': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.weblogic_admin_server,
    },
    {
        # TODO: Figure out how to know the role of the server, if there is no <admin-server-name>
        'name': 'WblInstance from config.xml',
        'code': 'weblogic_server',
        'transformers': {
            './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
            '.': partial(
                transformers.find_machine_and_cluster,
                machine_xpath='./wl_dom:machine/text()',
                cluster_xpath='./wl_dom:cluster/text()',
            ),
        },
        'loader': loaders.weblogic_server,
    },
    {
        'name': 'SoftwareComponent and WBlCluster from config.xml',
        'code': 'weblogic_cluster',
        'transformers': {
            './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
        },
        'loader': partial(loaders.weblogic_cluster, name_field='./wl_dom:name/text()'),
    },
    {
        'name': 'AbstractMachine from config.xml <machine> element',
        'code': 'weblogic_machine',
        'transformers': {
            '.': transformers.process_weblogic_machine,
        },
        'loader': loaders.weblogic_machine,
    },
    {
        'name': 'SoftwareComponent from APP DEPLOYMENT in config.xml',
        'code': 'weblogic_app_deployment',
        'validators': {
            './wl_dom:name/text()': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.fmw.config.APP_DEPLOYMENTS,
                table_name='fmw.config.APP_DEPLOYMENTS',
            ),
        },
        'transformers': {
            './wl_dom:name/text()': partial(base_transformers.lookup, table=lookup_tables.fmw.config.APP_DEPLOYMENTS),
            '.': transformers.find_deployment_targets_by_type,
        },
        'loader': partial(loaders.weblogic_app_deployment, name_field='./wl_dom:name/text()'),
    },
    {
        'name': 'WblDomain and SoftwareComponent from config.xml v8',
        'code': 'weblogic_domain_v8',
        'transformers': {
            '.': partial(transformers.find_weblogic_server_version, version_xpath='./@ConfigurationVersion'),
            './@Name': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.weblogic_domain_v8,
    },
    {
        'name': 'WblInstance from config.xml v8',
        'code': 'weblogic_server_v8',
        'transformers': {
            './@Name': partial(base_transformers.noop, field_name='name'),
            '.': partial(
                transformers.find_machine_and_cluster,
                machine_xpath='./@Machine',
                cluster_xpath='./@Cluster',
            ),
            './.': partial(transformers.find_weblogic_server_version, version_xpath='./@ServerVersion'),
        },
        'loader': loaders.weblogic_server_v8,
    },
    {
        'name': 'SoftwareComponent and WBlCluster from config.xml v8',
        'code': 'weblogic_cluster_v8',
        'transformers': {
            './@Name': partial(base_transformers.noop, field_name='name'),
        },
        'loader': partial(loaders.weblogic_cluster, name_field='./@Name'),
    },
    {
        'name': 'SoftwareComponent from APP DEPLOYMENT in config.xml v8',
        'code': 'weblogic_app_deployment_v8',
        'validators': {
            './@Name': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.fmw.config.APP_DEPLOYMENTS,
                table_name='fmw.config.APP_DEPLOYMENTS',
            ),
        },
        'transformers': {
            './@Name': partial(base_transformers.lookup, table=lookup_tables.fmw.config.APP_DEPLOYMENTS),
            '.': transformers.find_deployment_targets_by_type_v8,
        },
        'loader': partial(loaders.weblogic_app_deployment, name_field='./@Name'),
    },
    # comps.xml
    # These transformations are disabled for the FMW Simplified Analysis
    # {
    #     'name': 'SoftwareComponent from TL_LIST in comps.xml',
    #     'code': 'tl_list_comp_name',
    #     'validators': {
    #         '.': partial(
    #             validators.comps_comp_is_in_lookup_table_tuple,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #             table_name='fmw.comps.COMPS_COMPONENTS',
    #         ),
    #     },
    #     'transformers': {
    #         '.': partial(
    #             base_transformers.lookup_tuple_xpaths,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #         ),
    #     },
    #     'loader': base_loaders.store_software_and_related,
    # },
    # {
    #     'name': 'SoftwareComponent from COMP_LIST in comps.xml',
    #     'code': 'comp_list_comp_name',
    #     'validators': {
    #         '.': partial(
    #             validators.comps_comp_is_in_lookup_table_tuple,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #             table_name='fmw.comps.COMPS_COMPONENTS',
    #         ),
    #     },
    #     'transformers': {
    #         '.': partial(
    #             base_transformers.lookup_tuple_xpaths,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #         ),
    #     },
    #     'loader': base_loaders.store_software_and_related,
    # },
    # {
    #     'name': 'SoftwareComponent from COMP Name in comps.xml from LMS Collection Tool',
    #     'code': 'lms_comp_name',
    #     'validators': {
    #         '.': partial(
    #             validators.comps_comp_is_in_lookup_table_tuple,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #             table_name='fmw.comps.COMPS_COMPONENTS',
    #         ),
    #     },
    #     'transformers': {
    #         '.': partial(
    #             base_transformers.lookup_tuple_xpaths,
    #             table=lookup_tables.fmw.comps.COMPS_COMPONENTS,
    #             fields=['./@NAME', './EXT_NAME/text()', './@VER'],
    #         ),
    #     },
    #     'loader': partial(
    #         base_loaders.store_transformed_data,
    #         model_class=infrastructure.SoftwareComponent,
    #         tos=[(relations.IsOn, infrastructure.AbstractMachine)],
    #     ),
    # },
    # domain-registry.xml
    {
        'name': 'WblDomain and SoftwareComponent from domain-registry.xml',
        'code': 'weblogic_domain_from_domain_registry',
        'validators': {
            './@location': validators.contains_domain,
        },
        'transformers': {
            './@location': transformers.extract_domain,
        },
        'loader': loaders.weblogic_domain_from_domain_registry,
    },
    # registry.xml for WBL version < 12.1.2
    {
        'name': 'Host from registry.xml',
        'code': 'middleware_registry_host',
        'validators': {
            './@name': base_validators.host_name,
        },
        'transformers': {
            './@name': base_transformers.process_host_name,
        },
        'loader': loaders.weblogic_host,
    },
    # This transformation is disabled for the FMW Simplified Analysis
    # {
    #     'name': 'Java SoftwareComponent from registry.xml',
    #     'code': 'middleware_registry_java_installation',
    #     'validators': {
    #         '.': partial(
    #             base_validators.is_in_lookup_table_tuple,
    #             table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
    #             fields=['./@Name', './@JavaVersion'],
    #             table_name='fmw.registry_upto1212.REGISTRY_COMPONENTS',
    #             xpaths=True,
    #         ),
    #     },
    #     'transformers': {
    #         '.': partial(
    #             base_transformers.lookup_tuple_xpaths,
    #             table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
    #             fields=['./@Name', './@JavaVersion'],
    #         ),
    #     },
    #     'loader': partial(
    #         base_loaders.store_transformed_data,
    #         model_class=infrastructure.SoftwareComponent,
    #         tos=[(relations.IsOn, infrastructure.AbstractMachine)]
    #     ),
    # },
    {
        'name': 'SoftwareComponent from registry.xml',
        'code': 'middleware_registry_lessv12120',
        'validators': {
            '../@name': base_validators.host_name,
            '.': partial(
                validators.product_with_release_version_is_in_lookup_table,
                table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
                table_name='fmw.registry_upto1212.REGISTRY_COMPONENTS',
            ),
        },
        'transformers': {
            '../@name': base_transformers.process_host_name,
            '.': partial(
                transformers.lookup_product_with_release_version,
                table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
            ),
        },
        'loader': loaders.weblogic_product,
    },
    {
        'name': 'SoftwareComponent from registry.xml',
        'code': 'middleware_registry_components',
        'validators': {
            '.': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
                fields=['./@name', './@version'],
                table_name='fmw.registry_upto1212.REGISTRY_COMPONENTS',
                xpaths=True,
            ),
        },
        'transformers': {
            '.': partial(
                base_transformers.lookup_tuple_xpaths,
                table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
                fields=['./@name', './@version'],
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    # This transformation is disabled for the FMW Simplified Analysis
    # {
    #     'name': 'Nested SoftwareComponent from registry.xml',
    #     'code': 'middleware_registry_nested_components',
    #     'validators': {
    #         '.': partial(
    #             base_validators.is_in_lookup_table_tuple,
    #             table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
    #             fields=['./@name', '../@version'],
    #             table_name='fmw.registry_upto1212.REGISTRY_COMPONENTS',
    #             xpaths=True,
    #         ),
    #     },
    #     'transformers': {
    #         '.': partial(
    #             base_transformers.lookup_tuple_xpaths,
    #             table=lookup_tables.fmw.registry_upto1212.REGISTRY_COMPONENTS,
    #             fields=['./@name', '../@version'],
    #         ),
    #     },
    #     'loader': loaders.weblogic_nested_component,
    # },
    # registry.xml for WBl version >=12.1.2
    {
        'name': 'Distribution from registry.xml',
        'code': 'middleware_registry_distribution',
        'validators': {
            '.': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.fmw.registry_distributions.REGISTRY_DISTRIBUTIONS,
                fields=['./@name', './@version'],
                table_name='fmw.registry_distributions.REGISTRY_DISTRIBUTIONS',
                xpaths=True,
            ),
        },
        'transformers': {
            '.': partial(
                base_transformers.lookup_tuple_xpaths,
                table=lookup_tables.fmw.registry_distributions.REGISTRY_DISTRIBUTIONS,
                fields=['./@name', './@version'],
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    # TODO: revise the lookup tables and decide how to keep this transformation
    # {
    #     'name': 'Distribution feature component from registry.xml',
    #     'code': 'middleware_registry_feature_component',
    #     'validators': {
    #         '.': partial(
    #             validators.distribution_feature_component_is_in_lookup_table,
    #             table=lookup_tables.fmw.registry_distribution_features.DISTRIBUTION_FEATURES,
    #             table_name='fmw.registry_distribution_features.DISTRIBUTION_FEATURES',
    #         ),
    #         # './@version': partial(
    #         #    base_validators.is_in_lookup_table,
    #         #    table=lookup_tables.fmw.versions.weblogic.VERSIONS,
    #         #    table_name='fmw.versions.weblogic.VERSIONS',
    #         # ),
    #     },
    #     'transformers': {
    #         '.': partial(transformers.lookup_distribution_feature_component, table=lookup_tables.fmw.registry_distribution_features.DISTRIBUTION_FEATURES),
    #         # './@version': partial(base_transformers.lookup, table=lookup_tables.fmw.versions.weblogic.VERSIONS),
    #         # TODO: use the version from distribution for components normalized as "installation distribution"
    #         './@version': partial(base_transformers.noop, field_name='version'),
    #     },
    #     'loader': loaders.weblogic_product,
    # },
    {
        'name': 'Product-family from registry.xml',
        'code': 'middleware_registry_product_family',
        'validators': {
            '.': partial(
                validators.registry_distribution_product_family_is_in_lookup_table,
                table=lookup_tables.fmw.registry_distributions.REGISTRY_PRODUCT_FAMILY,
                table_name='fmw.registry_distributions.REGISTRY_PRODUCT_FAMILY',
            ),
        },
        'transformers': {
            './@name': partial(
                base_transformers.lookup,
                table=lookup_tables.fmw.registry_distributions.REGISTRY_PRODUCT_FAMILY,
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    # opmn.xml
    {
        'name': 'IasInstances from opmn.xml',
        'code': 'ias_instance',
        'transformers': {
            './@id': partial(base_transformers.noop, field_name='id'),
            '.': partial(base_transformers.noop, field_name='instance'),
        },
        'loader': loaders.store_ias_instance,
    },
    {
        'name': 'SoftwareComponent from opmn.xml',
        'code': 'ias_component',
        'validators': {
            '.': validators.validate_ias_component_data,
        },
        'transformers': {
            '.': transformers.extract_ias_component_data,
        },
        'loader': loaders.store_ias_components,
    },
    {
        'name': 'IasInstances from opmn.xml from LMS Collection Tool',
        'code': 'lms_ias_instance',
        'transformers': {
            './@id': partial(base_transformers.noop, field_name='id'),
            '.': partial(base_transformers.noop, field_name='instance'),
        },
        'loader': loaders.store_ias_instance,
    },
    {
        'name': 'SoftwareComponent from opmn.xml from LMS Collection Tool',
        'code': 'lms_ias_component',
        'validators': {
            '.': validators.validate_ias_component_data,
        },
        'transformers': {
            '.': transformers.extract_ias_component_data,
        },
        'loader': loaders.store_ias_components,
    },
]
