# %%
from raw_data_loading import base_processors


def process_grepme_subsection_generic(match, evidence_file, model, mapping):
    lines = base_processors.process_csv(match)
    base_processors.save_lines_to_model_with_mapping(lines, evidence_file, model, mapping, exclude_empty_values=True)


def process_grepebs_section(match, evidence_file, model, mapping):
    """Process GREPEBS section by cleaning the data and using standard CSV processing.

    GREPEBS data has lines like:
    GREPEBS>>,"SYS","DEPENDENCY$","TABLE",2019-04-17_00:56:15,2022-11-18_09:59:59,

    We need to remove the GREPEBS>> prefix and process as pure CSV.
    """
    # Get the body content from the regex match
    body = match.get('body', '')

    if not body.strip():
        return  # No data to process

    # Clean the data: remove GREPEBS>> prefix from each line
    lines = body.strip().split('\n')
    cleaned_lines = []

    for line in lines:
        if line.startswith('GREPEBS>>'):
            # Remove the GREPEBS>> prefix - this leaves us with pure CSV
            csv_line = line[9:]  # Remove 'GREPEBS>>' prefix
            if csv_line.strip():  # Only add non-empty lines
                cleaned_lines.append(csv_line)

    if not cleaned_lines:
        return  # No data to process after cleaning

    # Create a new match object with clean CSV data
    clean_match = {
        'body': '\n'.join(cleaned_lines),
    }

    # Use the standard CSV processor
    lines = base_processors.process_csv(clean_match)
    base_processors.save_lines_to_model_with_mapping(lines, evidence_file, model, mapping, exclude_empty_values=True)
