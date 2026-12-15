# %% [markdown]
# # Copy features
#
# Copy features from databases which are backed up with disaster recovery
# to the disaster recovery database

# %%
from zae_data_models import infrastructure, provided, relations

from taskrunner.graphdb import db

from shared import consolidated_paths as paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['features_copied']


# %%
path_to_db_features_related = paths.ConsolidatedDbFeatureCopy.to_db_features_related
path_to_db_software_components_related = paths.ConsolidatedDbFeatureCopy.to_software_components_related


# %%
def save_low_reliability_copy(model, only_provided_sources, db_handler=db):
    model._id = None

    if only_provided_sources:
        model._reliability = max(0, model._reliability - 30)

    db_handler.save(model)


# %%
def copy_db_feature(db_feature, dest_database, only_provided_sources, db_handler=db):
    db_features_related = db.get_related_iter(db_feature, path_to_db_features_related)
    software_components_related = db.get_related_iter(db_feature, path_to_db_software_components_related)

    save_low_reliability_copy(db_feature, only_provided_sources, db_handler=db_handler)
    db_handler.save_relation(db_feature, relations.BelongsTo(), dest_database)

    for db_feature_related in db_features_related:
        save_low_reliability_copy(db_feature_related, only_provided_sources, db_handler=db_handler)
        db_handler.save_relation(db_feature_related, relations.Uses(), db_feature)

    for software_component_related in software_components_related:
        save_low_reliability_copy(software_component_related, only_provided_sources, db_handler=db_handler)
        db_handler.save_relation(software_component_related, relations.Uses(), db_feature)


# %%
def copy_features_to_recovery_database(db_handler=db):
    path_to_backedup_database_exists = paths.ConsolidatedDatabase.to_backed_up_database
    path_to_dr_db_instance = paths.ConsolidatedDatabase.to_db_instance_via_is_connected
    path_to_sources = paths.TO_RAW_DATA

    # Paths to features on the backed up database and instance
    path_to_db_features = paths.ConsolidatedDatabase.to_backup_db_features
    path_to_oem_features = paths.ConsolidatedDatabase.to_backup_oem_features
    path_to_database_software_component = paths.ConsolidatedDatabase.to_database_software_component
    path_to_primary_database_software_component = paths.ConsolidatedDatabase.to_primary_database_software_component

    dr_databases = db.filter(
        infrastructure.ConsolidatedDatabase,
        select_related=[
            path_to_dr_db_instance,
            path_to_sources,
            path_to_db_features,
            path_to_oem_features,
            path_to_database_software_component,
            path_to_primary_database_software_component,
        ],
        **{path_to_backedup_database_exists: True},
    )

    provided_models = tuple(provided.model_list)

    for dr_database in dr_databases:
        # Lower the reliability of features if disaster recovery is only proven by provided data
        only_provided_sources = all(
            isinstance(source, provided_models) for source in dr_database._related[path_to_sources]
        )

        # Covers both standalone instances and pluggable databases/cdb$root: each is matched
        # independently of its container, since a container pairing doesn't imply its contained
        # databases are paired too, nor vice versa
        for db_feature in dr_database._related[path_to_db_features]:
            copy_db_feature(db_feature, dr_database, only_provided_sources, db_handler=db_handler)

        if dr_database._related[path_to_dr_db_instance]:
            dr_db_instance = dr_database._related[path_to_dr_db_instance][0]

            oem_features = dr_database._related[path_to_oem_features]
            for oem_feature in oem_features:
                save_low_reliability_copy(oem_feature, only_provided_sources, db_handler=db_handler)
                db_handler.save_relation(oem_feature, relations.Manages(), dr_db_instance)

        # Copy database software component version and edition from the primary to the backup
        try:
            dr_database_software = dr_database._related[path_to_database_software_component][0]
        except IndexError:
            # TODO: make sure all DR databases are properly consolidated
            # especially the ones from ADG
            dr_database_software = None
        try:
            primary_database_software = dr_database._related[path_to_primary_database_software_component][0]
        except IndexError:
            # TODO: make sure all DR databases are properly consolidated
            # especially the ones from ADG
            primary_database_software = None

        if dr_database_software and primary_database_software:
            if hasattr(dr_database_software, 'version'):
                db.update(
                    dr_database_software._id,
                    # TODO: Fix this in a better way, maybe in db.update()
                    {
                        **({'edition': primary_database_software.edition} if primary_database_software.edition else {}),
                    },
                )
            else:
                db.update(
                    dr_database_software._id,
                    # TODO: Fix this in a better way, maybe in db.update()
                    {
                        **({'edition': primary_database_software.edition} if primary_database_software.edition else {}),
                        **({'version': primary_database_software.version} if primary_database_software.version else {}),
                    },
                )

    results = {
        'counts': {
            'recovery_databases_found': len(dr_databases),
            'db_features_copied': sum(len(dr_database._related[path_to_oem_features]) for dr_database in dr_databases),
            'oem_features_copied': sum(len(dr_database._related[path_to_db_features]) for dr_database in dr_databases),
        },
    }

    return results


# %%
def run(*args):
    with db.create_batch() as batch_db:
        results = copy_features_to_recovery_database(db_handler=batch_db)

    return {'features_copied': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
