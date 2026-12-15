# %%
import pandas

from zae_data_models import files, provided, relations

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions
from shared import raw_paths


def process_xlsx_data(data, evidence_file, model_class):
    """Process data which was parsed from an xlsx file as a DataFrame.

    Keep only the columns we are interested in.
    Remove fully empty rows.
    Ignore empty cells.

    Create EvidenceSet and EvidenceFile objects as needed to capture the origin of the data.

    Note: model_class parameter needs to be of type provided.HardwareInfrastructure

    """
    path_to_evidence_set = raw_paths.EvidenceFile.to_evidence_set
    path_to_evidence_file = raw_paths.EvidenceSet.to_evidence_files
    inferred_file_lookup = {}

    data = data.dropna(axis=0, how='all')
    evidence_set = db.get_one_related(evidence_file, path_to_evidence_set)

    seen_machines = set()

    with db.create_batch() as batch_db:
        for row in data.itertuples(index=False):
            row_data = {
                key: (value.lower() if key != 'received_data_source' else value).strip()
                for key, value in row._asdict().items()
                if not pandas.isna(value)
            }

            if model_class is provided.HardwareInfrastructure:
                machine_row = (
                    row_data.get('machine_name'),
                    row_data.get('domain_name'),
                    row_data.get('infrastructure_technology'),
                    row_data.get('host_server_name'),
                    row_data.get('vcenter_server_name'),
                )
            else:
                raise RuntimeError(f'Unsupported model_class: {model_class}')

            if machine_row in seen_machines and row_data['infrastructure_technology'] != 'lpar cpu pool':
                raise exceptions.InvalidInputDataError(
                    f'Data has multiple rows for machine {machine_row}. '
                    'Please remove the duplicate entries from the provided data and restart the run.',
                )

            if row_data['infrastructure_technology'] != 'lpar cpu pool':
                seen_machines.add(machine_row)

            provided_data = model_class(**row_data)
            base_processors.save_raw_model(provided_data, evidence_file, batch_db)

            # Save relations for the raw data record
            if 'received_data_source' in row_data:
                for source in row_data['received_data_source'].split(';'):
                    source = source.strip()

                    try:
                        # Check whether source has been encountered in current evidence_file
                        inferred_file = inferred_file_lookup[source]
                    except KeyError:
                        # Source not yet seen
                        try:
                            # Check whether source is a known evidence file in this evidence set
                            inferred_file = db.get_one_related(
                                evidence_set,
                                path_to_evidence_file,
                                name=source,
                            )
                        except (MultipleObjectsReturned, ObjectDoesNotExist):
                            # File not in input, or found multiple, create new inferred EvidenceFile
                            inferred_file = files.EvidenceFile(
                                identified_evidence_set_type=evidence_file.identified_evidence_set_type,
                                identified_type=evidence_file.identified_type,
                                name=source,
                                inferred=True,
                                path=evidence_file.path,
                            )
                            batch_db.save(inferred_file)
                            batch_db.save_relation(evidence_set, relations.Contains(), inferred_file)

                        inferred_file_lookup[source] = inferred_file
                        batch_db.save_relation(evidence_file, relations.RefersTo(), inferred_file)

                    batch_db.save_relation(provided_data, relations.FoundIn(), inferred_file)
