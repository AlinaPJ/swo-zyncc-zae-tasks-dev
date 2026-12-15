# %%
from zae_data_models import infrastructure, relations

from taskrunner.graphdb import db

from transformations import base_loaders


def software_component_with_sql_server_db_instance(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Store a software component and, for SQL Server components, a ghost DbInstance owning it.

    The SQL Server sheet of the Microsoft SDD report is built from DbInstances, so SQL Server components
    without a DbInstance are skipped, even when they are assumed to have a Standard edition.
    """
    software_component = base_loaders.store_software_and_related(
        merged_data,
        data_by_field,
        raw_data_model,
        db_handler=db_handler,
    )

    if software_component and software_component.name and 'sql server' in software_component.name.lower():
        database_instance = infrastructure.DbInstance(_reliability=0)
        base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.Has(),
            database_instance,
            db_handler=db_handler,
        )

    return software_component
