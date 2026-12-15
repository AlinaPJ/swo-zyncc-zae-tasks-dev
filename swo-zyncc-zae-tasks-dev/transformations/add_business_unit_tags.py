# %%
from zae_data_models import files, raw_data_loading_model_list, relations, tag

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import raw_paths

# %%
INPUT = ['transformation_metadata']
OUTPUT = ['add_business_unit_tags']

# %%
path_to_transformed = raw_paths.RawDataModel.to_transformed


# %%
def get_evidence_set_tag_map():
    """Generate business unit tags from all evidence sets and return a map that assigns evidence_set_id to business_unit_tag."""
    evidence_set_tag_map = {}
    bu_tags = {}
    for evidence_set in db.filter_iter(files.EvidenceSet, business_unit__ne=None):
        bu_tag = bu_tags.setdefault(
            evidence_set.business_unit,
            tag.Tag(
                key='business_unit',
                value=evidence_set.business_unit,
                provided=True,
            ),
        )

        evidence_set_tag_map[evidence_set._id] = bu_tag
    return evidence_set_tag_map


# %%
def add_business_unit_tags():
    """Add business unit tags to transformed records."""
    with db.create_batch() as batch_db:
        evidence_set_tag_map = get_evidence_set_tag_map()
        for raw_data_model in raw_data_loading_model_list:
            raw_data_models = db.filter_iter(
                raw_data_model,
                **{path_to_transformed: True},
                select_related=[path_to_transformed],
            )
            for model in raw_data_models:
                bu_tag = evidence_set_tag_map.get(model._evidence_set_id)
                if not bu_tag:
                    continue
                # Apply business unit tag to transformed records
                for transformed_record in model._related[path_to_transformed]:
                    if type(transformed_record).__name__.startswith('Consolidated'):
                        continue
                    batch_db.save_relation(
                        bu_tag,
                        relations.AppliesTo(),
                        transformed_record,
                    )


# %%
def run(*args):
    add_business_unit_tags()
    report_result(
        status=Impact.SUCCESS,
        message='Business unit tags added to transformed records successfully.',
    )

    return {'add_business_unit_tags': 'completed'}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
