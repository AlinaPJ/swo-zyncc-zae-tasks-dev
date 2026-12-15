# %% [markdown]
# # Validate and report evidence files
#
# Validate evidence files and flatten sections result

# %%
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from raw_data_loading.coverage import determine_coverage

# %%
INPUT = ['raw_data_loading_metadata']
OUTPUT = ['validated_evidence_files']


# %%
def process_sections(results, flattened_sections, reasons):
    for section in results:
        section_name = section['name']
        section_status = section.get('status', 'not_reached')
        report_upto_here = section.get('report_upto_here', False)
        subsections = section.get('matchers', [])

        if section_status != 'success':
            reasons.append(f'{section_status.capitalize()} in section {section_name}')

        if subsections and not report_upto_here:
            process_sections(subsections, flattened_sections, reasons)
        else:
            flattened_sections.append((section_name, section_status))


# %%
def validate_evidence_file(evidence_file, results, line_count):
    # An evidence file is invalid if any of the top level sections are not successful
    valid = not any(section['status'] != 'success' for section in results)
    impact = max((section['impact'] for section in results), default=Impact.SUCCESS)

    reasons = []
    flattened_sections = []
    process_sections(results, flattened_sections, reasons)
    successful_sections = sum(1 for _, value in flattened_sections if value == 'success')

    db.update(evidence_file._id, {'valid': valid})

    return {
        'valid': valid,
        'impact': impact,
        'reasons': reasons if not valid else None,
        'sections': flattened_sections,
        'found': successful_sections,
        'total': len(flattened_sections),
        'coverage': determine_coverage(results, line_count),
    }


# %%
def run(raw_data_loading_metadata):
    validated_evidence_files = {
        evidence_file: validate_evidence_file(evidence_file, results, evidence_file.line_count)
        for evidence_file, results in raw_data_loading_metadata.items()
    }
    failure_count = sum(1 for value in validated_evidence_files.values() if not value['valid'])

    if failure_count:
        try:
            failure_impact = max(value['impact'] for value in validated_evidence_files.values())
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(count=failure_count, status=Impact.ERROR, message=f'{failure_count} invalid evidence file(s)')

    return {'validated_evidence_files': validated_evidence_files}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
