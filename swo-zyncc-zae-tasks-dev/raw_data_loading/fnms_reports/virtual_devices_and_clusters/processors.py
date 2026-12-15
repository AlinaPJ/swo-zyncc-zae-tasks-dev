# %%
from zae_data_models import relations

from taskrunner.graphdb import db

from raw_data_loading import base_processors
from raw_data_loading.exceptions import InvalidInputDataError


def process_virtual_devices_and_clusters(csv_data, evidence_file, model_class):
    cluster_model = False
    host_model = False
    pool_model = False

    with db.create_batch() as batch_db:
        for count, row in enumerate(csv_data):
            if count == 0:
                if row['name'] != 'Unclustered hosts and VMs':
                    raise InvalidInputDataError(
                        f"The file '{evidence_file.name}' has been manually altered by the customer. Please request new data.",
                    )
                else:
                    continue

            if row['type'] == 'Cluster':
                cluster_model = model_class(**row)
                base_processors.save_raw_model(cluster_model, evidence_file, batch_db)
            elif row['type'] == 'Host':
                host_model = model_class(**row)
                base_processors.save_raw_model(host_model, evidence_file, batch_db)

                pool_model = False
                if cluster_model:
                    batch_db.save_relation(cluster_model, relations.Contains(), host_model)
            elif row['type'] == 'Pool':
                pool_model = model_class(**row)
                base_processors.save_raw_model(pool_model, evidence_file, batch_db)
                if host_model:
                    batch_db.save_relation(host_model, relations.Contains(), pool_model)
            elif row['type'] == 'Virtual machine':
                virtual_model = model_class(**row)
                base_processors.save_raw_model(virtual_model, evidence_file, batch_db)
                if pool_model:
                    batch_db.save_relation(pool_model, relations.Contains(), virtual_model)
                elif host_model:
                    batch_db.save_relation(host_model, relations.Contains(), virtual_model)
