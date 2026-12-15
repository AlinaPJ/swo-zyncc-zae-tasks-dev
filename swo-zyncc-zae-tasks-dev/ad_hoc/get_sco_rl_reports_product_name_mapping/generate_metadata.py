# %%
import json

from datetime import datetime

from taskrunner.consts import settings

from licensing.reports.entitlements_licenses_product_name_mapping import PRODUCT_MAPPING
from licensing.reports.reports_catalog import REPORTS_CATALOG

# %%
if __name__ == '__main__':
    # This generates a mock metadata file
    metadata = {
        'generated_at': datetime.now().isoformat(),
        'reports': REPORTS_CATALOG,
        'product_mapping': PRODUCT_MAPPING,
    }
    metadata_file = settings.output_path / 'product_metadata.json'
    metadata_file.write_text(json.dumps(metadata, indent=2))
    print(f'Written {len(metadata)} entries to {metadata_file}')

    # This generates a file which just contains the enums used for mapping product types between the SCO and Required Licenses reports
    # Useful for debugging which things get mapped together without all the extra fields
    type_mapping = [
        {
            'sco_product_type': entry.get('sco_product_type'),
            'rl_product_type': entry.get('rl_product_type'),
        }
        for entry in PRODUCT_MAPPING
    ]
    type_mapping_file = settings.output_path / 'product_type_mapping.json'
    type_mapping_file.write_text(json.dumps(type_mapping, indent=2))
    print(f'Written {len(type_mapping)} entries to {type_mapping_file}')
