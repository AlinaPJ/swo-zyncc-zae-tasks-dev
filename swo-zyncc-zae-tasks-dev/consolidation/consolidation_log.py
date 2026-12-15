# %% [markdown]
# # Consolidation log
#
# Use this task to see what happened to a record during consolidation.
# The output of this task will be a chronological log of all the groups the
# record was eventually consolidated with, and which rules created those groups.
#
# For example:
# if `RECORD_TO_INSPECT` is 'infrastructure_abstract_machine/0444asdf'
# the output might look like this:
#
# ```
# [
#     {
#         "name": "Example consolidation rule #1",
#         "groups": [
#             [
#                 "infrastructure_abstract_machine/0111asdf",
#                 "infrastructure_abstract_machine/0222asdf",
#                 "infrastructure_abstract_machine/0333asdf",
#             ]
#         ]
#     },
#     {
#         "name": "Example consolidation rule #2",
#         "groups": [
#             [
#                 "infrastructure_abstract_machine/0111asdf",
#                 "infrastructure_abstract_machine/0444asdf",
#             ]
#         ]
#     }
# ]
# ```
#
# The output has groups that do not contain the record we're looking for,
# but these groups all contain a record that was eventually consolidated with the one
# we're looking for. This task will start with the `_id` you provide it with,
# and then it will retrieve every other `_id` that the record was consolidated with
# and return every section that consolidated any of those records.

# %%
from zae_data_models import get_model

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import consolidated_paths as paths

# %%
INPUT = ['ghostbusting_metadata', 'consolidation_metadata']
OUTPUT = ['consolidation_log']

# ⚠️ Put `_id` to inspect here!
# E.g. `RECORD_TO_INSPECT = 'infrastructure_abstract_machine/0123asdf'`
# Don't forget to revert this change before committing though!
RECORD_TO_INSPECT = ''


def flatten_sections(sections):
    flattened = []
    for section in sections:
        if section.get('subsections'):
            flattened.extend(flatten_sections(section['subsections']))
        else:
            flattened.append(section)
    return flattened


def get_consolidation_groups_for_record(
    flattened_sections,
    record_id,
):
    # not guaranteed to contain 'consolidated_', but we remove it anyway
    record_id = record_id.removeprefix('consolidated_')
    # check that the model actually exists
    model = db.get(get_model(record_id), _id=record_id)
    record_ids = {
        record._id
        for record in db.get_related(
            model,
            paths.consolidates_chain(
                get_model(f'consolidated_{record_id}'),
                get_model(record_id),
            ),
        )
    }

    result = []
    for section in flattened_sections:
        groups = [group for group in section['consolidated_groups'] if not record_ids.isdisjoint(group)]
        if groups:
            result.append({'name': section['name'], 'groups': groups})

    return result


# %%
def run(ghostbusting_output, consolidation_output):
    if not RECORD_TO_INSPECT:
        report_result(
            status=Impact.WARNING,
            message='RECORD_TO_INSPECT not set, skipping.',
        )
        return {'consolidation_log': []}

    combined_outputs = ghostbusting_output + consolidation_output
    flattened_sections = flatten_sections(combined_outputs)

    relevant_sections = get_consolidation_groups_for_record(
        flattened_sections,
        RECORD_TO_INSPECT,
    )
    report_result(
        count=len(relevant_sections),
        status=Impact.SUCCESS,
        message=f'{len(relevant_sections)} sections relevant to RECORD_TO_INSPECT.',
    )
    return {'consolidation_log': relevant_sections}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
