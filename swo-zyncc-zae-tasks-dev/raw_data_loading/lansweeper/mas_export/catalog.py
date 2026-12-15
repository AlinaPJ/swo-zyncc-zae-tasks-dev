# %%
from functools import partial

from raw_data_loading import validators
from raw_data_loading.lansweeper.mas_export import processors


def get_xlsx_section_from_csv_catalog(evidence_file_type):
    """Import one CSV section and adapt its matchers for xlsx processing."""
    module_path = f'raw_data_loading.lansweeper.{evidence_file_type}.catalog'
    imported = __import__(module_path, fromlist=['MODEL_CLASS', 'SECTIONS'])

    model_class = imported.MODEL_CLASS
    sections = imported.SECTIONS

    if len(sections) != 1:
        raise NotImplementedError(
            'Support for multiple sections in lansweeper worksheets has not yet been implemented.',
        )

    csv_section = sections[0]
    csv_matchers = csv_section.get('matchers', [])

    # Adapt CSV matchers for xlsx use by replacing the processor
    xlsx_matchers = []
    for matcher in csv_matchers:
        adapted_matcher = matcher.copy()
        adapted_matcher['processor'] = partial(
            processors.process_xlsx_data,
            model_class=model_class,
        )
        xlsx_matchers.append(adapted_matcher)

    return {
        'name': csv_section.get('name', evidence_file_type),
        'valid_if': csv_section.get('valid_if', validators.only_one),
        'matchers': xlsx_matchers,
    }


def build_sections_for_evidence_types():
    """Build xlsx sections for all supported evidence types."""
    evidence_types = [
        'ad_users',
        'all_azure_vms',
        'all_devices',
        'all_physical_servers',
        'all_software',
        'all_sql_servers',
        'all_virtual_machines',
        'cluster_overview',
        'logged_on_users_per_device',
    ]

    return [get_xlsx_section_from_csv_catalog(evidence_type) for evidence_type in evidence_types]


SECTIONS = build_sections_for_evidence_types()
