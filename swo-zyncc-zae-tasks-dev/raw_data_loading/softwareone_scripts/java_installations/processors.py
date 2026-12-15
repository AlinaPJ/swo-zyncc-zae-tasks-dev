# %%
import regex as re

from zae_data_models import generic, softwareone_script

from raw_data_loading import base_processors, exceptions
from raw_data_loading.softwareone_scripts.java_installations import regexes


def process_machine_os_type(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(machine_os_type=match['os_type'])
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_machine_os_specs(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(machine_os_specs=match['os_specs'])
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_script_version(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(script_version=match['version'])
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_collection_date_and_time(match, evidence_file):
    processed_metadata = generic.ProcessedMetadata(collection_date=match['date'], collection_time=match['time'])
    base_processors.save_raw_model(processed_metadata, evidence_file)


def process_java_installation_table(match, evidence_file):
    if match['content'] is not None:
        matches = re.finditer(regexes.TABLE_LINES, match['content'], re.MULTILINE)

        if len(list(matches)) == 0:
            raise exceptions.SectionNotFoundError('No match found for the subregexes')

        for match_object in re.finditer(regexes.TABLE_LINES, match['content'], re.MULTILINE):
            java_installations = softwareone_script.JavaInstallations(
                machine_name=match_object.group('machine_name'),
                collection_date=match_object.group('collection_date'),
                collection_type=match_object.group('collection_type'),
                java_installation_path=match_object.group('installation_path'),
                java_version_info=match_object.group('version_info'),
            )

            base_processors.save_raw_model(java_installations, evidence_file)
