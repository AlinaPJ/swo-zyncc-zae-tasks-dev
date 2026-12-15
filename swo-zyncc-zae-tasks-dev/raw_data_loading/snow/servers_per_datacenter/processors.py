# %%
from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_servers_per_datacenter(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            if row['host_computer_name'] and row['host_computer_name'].startswith(('Quantity: ', 'Total: ')):
                continue

            datacenter_name, _, cluster_name = row['datacenter_name'].removeprefix('Datacenter name: ').partition('/')
            row.pop('datacenter_name')
            raw_model = model_class(
                **row,
                datacenter=datacenter_name,
                cluster=cluster_name or None,
            )
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)
