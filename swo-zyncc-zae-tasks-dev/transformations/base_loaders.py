# %%
import copy

from zae_data_models import files, generic, infrastructure, provided, relations, tag, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db
from taskrunner.task_utils.utils import registered_lru_cache

from transformations import base_transformers, exceptions, utils

# TODO: figure out all the models that will need to be skipped
HARDWARE_RELATED_MODELS = (
    tangible.Cpu
    | tangible.PhysicalMachine
    | infrastructure.CpuConfiguration
    | infrastructure.CpuPoolConfiguration
    | infrastructure.LdomConfiguration
    | infrastructure.LparConfiguration
    | infrastructure.NparConfiguration
    | infrastructure.OvmConfiguration
    | infrastructure.PhysicalConfiguration
    | infrastructure.VirtualConfiguration
    | infrastructure.VmwareVirtualConfiguration
    | infrastructure.VparConfiguration
    | infrastructure.WparConfiguration
    | infrastructure.ZoneConfiguration
)


@registered_lru_cache
def should_skip_hardware():
    """Check if a Hardware Infrastructure Report was provided as input."""
    return bool(
        db.filter(
            files.EvidenceFile,
            identified_type='hardware_infrastructure',
            identified_evidence_set_type='provided',
        ),
    )


def check_should_skip_model(model, raw_data_model):
    """Check if a model should not be saved.

    Currently it starts by checking if a Hardware Infrastructure Report was provided as input.
    If the report was provided:
        - the raw_data_model is of type HardwareInfrastructure don't skip
        - the model is part of the hardware related models list skip
        - the model is a Software Component of type OS skip
    """
    if should_skip_hardware():
        if isinstance(raw_data_model, provided.HardwareInfrastructure):
            return False
        if isinstance(model, HARDWARE_RELATED_MODELS):
            return True
        if isinstance(model, infrastructure.SoftwareComponent) and model.type == SoftwareComponentType.OPERATING_SYSTEM:
            return True
    return False


def save_relation_if_models_exist(from_model, relation, to_model, db_handler=db):
    """Save a relation from one model to another if both models exist."""
    if not from_model._id or not to_model._id:
        return None

    db_handler.save_relation(from_model, relation, to_model)


def store_transformed_model(transformed_model, raw_data_model, db_handler=db):
    """Save a transformed model to the database.

    Also save a proves relation from the raw data model.
    Optionally a db handler can be provided, in case a batch is used.

    Note: If a Hardware Infrastructure Report is part of the input some models will not be saved.
    """
    if check_should_skip_model(transformed_model, raw_data_model):
        return None

    if transformed_model._reliability is None:
        transformed_model._reliability = raw_data_model.__reliability__
    db_handler.save(transformed_model)
    db_handler.save_relation(raw_data_model, relations.Proves(), transformed_model)


def store_transformed_data(
    merged_data,
    data_by_field,
    raw_data_model,
    model_class,
    froms=None,
    tos=None,
    db_handler=db,
):
    """Store a transformed using the merged transformed data.

    Include a link back to the raw_data_model using the Proves relation.
    Optionally create ghost objects related to the transformed model via specified relations.
    The froms and tos keywords can include a list of tuples containing the ghost model class
    and the relation (reversed order for the tos).

    """
    froms = froms or []
    tos = tos or []

    transformed_model = model_class(**merged_data)
    store_transformed_model(transformed_model, raw_data_model, db_handler=db_handler)

    for from_model_class, relation_class in froms:
        from_model = from_model_class(_reliability=0)
        store_transformed_model(from_model, raw_data_model, db_handler=db_handler)

        save_relation_if_models_exist(from_model, relation_class(), transformed_model, db_handler=db_handler)

    for relation_class, to_model_class in tos:
        to_model = to_model_class(_reliability=0)
        store_transformed_model(to_model, raw_data_model, db_handler=db_handler)

        save_relation_if_models_exist(transformed_model, relation_class(), to_model, db_handler=db_handler)

    return transformed_model


def get_script_execution_date(raw_data_model):
    if raw_data_model._reference_key:
        hashable_reference_key = tuple(raw_data_model._reference_key.items())
    else:
        hashable_reference_key = None
    return get_script_execution_date_for_evidence_set_id(raw_data_model._evidence_set_id, hashable_reference_key)


@registered_lru_cache
def get_script_execution_date_for_evidence_set_id(evidence_set_id, reference_key):
    if reference_key:
        reference_key = dict(reference_key)

    processed_metadata = db.filter_iter(
        generic.ProcessedMetadata,
        date__ne=None,
        _evidence_set_id=evidence_set_id,
        _reference_key=reference_key,
    )

    if not processed_metadata:
        raise exceptions.LoaderError('Unable to find script execution date in Processed Metadata.')

    # Add UTC timezone
    return processed_metadata[0].date.replace('_', ' ')[:16] + '+00:00'


def store_software_and_related(merged_data, data_by_field, raw_data_model, abstract_machine=None, db_handler=db):
    if not merged_data or merged_data in [utils.VALID, utils.IGNORED]:
        return None

    nested_software = copy.deepcopy(merged_data)
    related_components = nested_software.pop('_', [])
    if abstract_machine:
        stored_software = infrastructure.SoftwareComponent(**nested_software)
        store_transformed_model(stored_software, raw_data_model, db_handler=db_handler)

        save_relation_if_models_exist(stored_software, relations.IsOn(), abstract_machine, db_handler=db_handler)
    else:
        stored_software = store_transformed_data(
            nested_software,
            None,
            raw_data_model,
            infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
            db_handler=db_handler,
        )

    for related_component in related_components:
        cleaned_related_component = base_transformers.clean_lookup_value(related_component)
        stored_related_software = store_software_and_related(
            cleaned_related_component,
            None,
            raw_data_model,
            abstract_machine,
            db_handler=db_handler,
        )
        if stored_related_software:
            save_relation_if_models_exist(
                stored_software,
                relations.Uses(),
                stored_related_software,
                db_handler=db_handler,
            )
    return stored_software


def tag_transformed_record(record, data, raw_data_model, db_handler=db):
    tag_transformed_records([record], data, raw_data_model, db_handler=db)


def tag_transformed_records(records, data, raw_data_model, db_handler=db):
    if not data:
        return None

    found_tag = tag.Tag(**data)
    store_transformed_model(found_tag, raw_data_model, db_handler)
    for record in records:
        save_relation_if_models_exist(found_tag, relations.AppliesTo(), record, db_handler=db_handler)


def dummy_loader(merged_data, data_by_field, raw_data_model, db_handler=db):
    pass
