# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db

from transformations import base_loaders


def software_one_java_installations(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['machine_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.store_software_and_related(
        data_by_field['java_version_info'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )
