# %%
from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions, xml_utils


def process_xpath_elements(match, evidence_file, model, mapping=None, optional_mapping=None):
    """Processes elements matching the XPath.

    For each element map first value found via XPath to fields on the raw data model

    """
    with db.create_batch() as batch_db:
        for matched_element in match:
            kwargs = {}
            for xpath, field_name in (mapping or {}).items():
                try:
                    xpath_match = xml_utils.perform_xpath(matched_element, xpath)[0]
                except IndexError:
                    raise exceptions.MappingKeyNotFoundError(f'No match for XPath: {xpath}')

                if xpath_match.text is not None:
                    kwargs[field_name] = xpath_match.text.strip().lower()

            if optional_mapping:
                for xpath, field_name in optional_mapping.items():
                    try:
                        xpath_match = xml_utils.perform_xpath(matched_element, xpath)[0]
                    except IndexError:
                        continue

                    if xpath_match.text is not None:
                        kwargs[field_name] = xpath_match.text.strip().lower()

            if not kwargs:
                continue

            raw_model = model(**kwargs)
            base_processors.save_raw_model(raw_model, evidence_file, db_handler=batch_db)
