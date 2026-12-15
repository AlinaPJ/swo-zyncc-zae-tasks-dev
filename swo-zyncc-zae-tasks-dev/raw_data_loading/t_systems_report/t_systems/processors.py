# %%
import pandas

from zae_data_models import relations, vmw_pcli

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_xlsx_hosts_data(data, evidence_file):
    data_to_keep = data.dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            dict_row = row._asdict()

            host_data = {
                column_name: value
                for column_name, value in dict_row.items()
                if not pandas.isna(value) and column_name not in ['datacenter', 'cluster']
            }

            host_model = vmw_pcli.Vmhost(**host_data)
            base_processors.save_raw_model(host_model, evidence_file, batch_db)

            cluster_name = dict_row['cluster'] if not pandas.isna(dict_row['cluster']) else None
            cluster_model = vmw_pcli.Cluster(name=cluster_name)
            base_processors.save_raw_model(cluster_model, evidence_file, batch_db)
            db.save_relation(cluster_model, relations.Contains(), host_model)

            datacenter_name = dict_row['datacenter'] if not pandas.isna(dict_row['datacenter']) else None
            datacenter_model = vmw_pcli.Datacenter(name=datacenter_name)
            base_processors.save_raw_model(datacenter_model, evidence_file, batch_db)
            db.save_relation(datacenter_model, relations.Contains(), host_model)

            # Assuming vCenter server version 6.0.0 for licensing to avoid SDD issues
            viserver = vmw_pcli.Defaultviserver(version='6.0.0')
            base_processors.save_raw_model(viserver, evidence_file, batch_db)
            db.save_relation(viserver, relations.Contains(), host_model)


def process_xlsx_virtual_data(data, evidence_file):
    data_to_keep = data.dropna(axis=0, how='all')

    excluded_columns = [
        'cluster',
        'datacenter',
        'dns',
        'extension_data_client_serviceurl',
        'extension_data_name',
        'vm',
    ]

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            dict_row = row._asdict()

            virtual_data = {
                column_name: value
                for column_name, value in dict_row.items()
                if not pandas.isna(value) and column_name not in excluded_columns
            }

            if not isinstance(dict_row['dns'], float):
                if data_to_keep['dns'].value_counts()[dict_row['dns']] > 1:
                    virtual_data['name'] = dict_row['vm']
                else:
                    virtual_data['name'] = dict_row['dns']
            else:
                virtual_data['name'] = dict_row['vm']

            virtual_model = vmw_pcli.Virtualmachine(**virtual_data)
            base_processors.save_raw_model(virtual_model, evidence_file, batch_db)

            host_data = {
                column_name: value
                for column_name, value in dict_row.items()
                if not pandas.isna(value) and column_name in ['extension_data_name', 'extension_data_client_serviceurl']
            }

            host_model = vmw_pcli.Vmhost(**host_data)
            base_processors.save_raw_model(host_model, evidence_file, batch_db)
            db.save_relation(host_model, relations.Contains(), virtual_model)

            cluster_name = dict_row['cluster'] if not pandas.isna(dict_row['cluster']) else None
            cluster_model = vmw_pcli.Cluster(name=cluster_name)
            base_processors.save_raw_model(cluster_model, evidence_file, batch_db)
            db.save_relation(cluster_model, relations.Contains(), host_model)

            datacenter_name = dict_row['datacenter'] if not pandas.isna(dict_row['datacenter']) else None
            datacenter_model = vmw_pcli.Datacenter(name=datacenter_name)
            base_processors.save_raw_model(datacenter_model, evidence_file, batch_db)
            db.save_relation(datacenter_model, relations.Contains(), host_model)
