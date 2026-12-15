# %%

from zae_data_models import azure_exports, relations

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_csv_data(csv_data, evidence_file, model_mappings):
    """Process CSV data and save raw models to the database.

    Args:
        csv_data: Iterable of row dictionaries (already mapped to model fields).
        evidence_file: The EvidenceFile being processed.
        model_mappings: List of (model_class, field_list) tuples defining which
            fields go to which model.

    """
    with db.create_batch() as batch_db:
        for row in csv_data:
            save_azure_exports_raw(row, evidence_file, model_mappings, batch_db)


def save_azure_exports_raw(row, evidence_file, model_mappings, db_handler=db):
    """Save a single row's data across multiple related raw models."""
    saved_models = {}

    for model_class, fields in model_mappings:
        kwargs = {field: row.get(field) for field in fields if row.get(field) is not None}
        if kwargs:
            raw_model = model_class(**kwargs)
            base_processors.save_raw_model(raw_model, evidence_file, db_handler)
            saved_models[model_class] = raw_model

    # Create relations based on the data model hierarchy
    _save_relations(saved_models, db_handler)


def _save_relations(saved_models, db_handler):
    """Save relations between the saved models following the defined hierarchy."""
    # SubscriptionProperties belongs to Subscription (1-1)
    if azure_exports.SubscriptionProperties in saved_models and azure_exports.Subscription in saved_models:
        db_handler.save_relation(
            saved_models[azure_exports.SubscriptionProperties],
            relations.BelongsTo(),
            saved_models[azure_exports.Subscription],
        )

    # Subscription contains ResourceGroup (1-M)
    if azure_exports.Subscription in saved_models and azure_exports.ResourceGroup in saved_models:
        db_handler.save_relation(
            saved_models[azure_exports.Subscription],
            relations.Contains(),
            saved_models[azure_exports.ResourceGroup],
        )

    # ResourceGroup contains Resource (1-M)
    if azure_exports.ResourceGroup in saved_models and azure_exports.Resource in saved_models:
        db_handler.save_relation(
            saved_models[azure_exports.ResourceGroup],
            relations.Contains(),
            saved_models[azure_exports.Resource],
        )

    # ResourceProperties belongs to Resource (1-1)
    if azure_exports.ResourceProperties in saved_models and azure_exports.Resource in saved_models:
        db_handler.save_relation(
            saved_models[azure_exports.ResourceProperties],
            relations.BelongsTo(),
            saved_models[azure_exports.Resource],
        )
