# %%
import csv
import logging
import re

from taskrunner.consts import settings

from raw_data_loading import utils

logger = logging.getLogger('zae')

# Change the below values before running
path_relative_to_input = ''
output_correct_name = 'correct.csv'
output_erroneous_name = 'erroneous.csv'
write_erroneous = False

INTEREST_VALUES = {'java', 'jdk', 'jre', 'sdk', 'jmc', 'missioncontrol', 'j2re', 'j2sdk'}
REGEX_INTEREST_VALUES = [re.compile(re.escape(value), re.IGNORECASE) for value in INTEREST_VALUES]


# %%
def row_matches_interest_values(row):
    row_text = ' '.join(value for value in row.values() if value)
    return any(pattern.search(row_text) for pattern in REGEX_INTEREST_VALUES)


# %%
class DefaultDialect(csv.excel):
    delimiter = ';'


def determine_csv_dialect(file_path, file_encoding):
    with file_path.open('r', encoding=file_encoding, newline='') as input_stream:
        sample = input_stream.read(4096)

    try:
        return csv.Sniffer().sniff(sample, delimiters=';,\t')
    except csv.Error:
        return DefaultDialect


# %%
def main():
    input_path = settings.input_path / path_relative_to_input
    output_correct_path = settings.output_path / output_correct_name
    output_erroneous_path = settings.output_path / output_erroneous_name if write_erroneous else None

    if not input_path.exists() or not input_path.is_file():
        raise FileNotFoundError(f'Input CSV file not found: {input_path}')

    file_encoding = utils.determine_encoding(input_path)
    csv_dialect = determine_csv_dialect(input_path, file_encoding)

    with input_path.open('r', encoding=file_encoding, newline='') as input_stream:
        reader = csv.DictReader(input_stream, dialect=csv_dialect)

        if reader.fieldnames is None:
            raise ValueError(f'Input CSV file has no header row: {input_path}')

        with output_correct_path.open('w', encoding='utf-8-sig', newline='') as correct_output:
            correct_writer = csv.DictWriter(
                correct_output,
                fieldnames=reader.fieldnames,
                dialect=csv_dialect,
            )
            correct_writer.writeheader()

            matching_rows = 0
            non_matching_rows = 0

            if write_erroneous:
                with output_erroneous_path.open('w', encoding='utf-8-sig', newline='') as erroneous_output:
                    erroneous_writer = csv.DictWriter(
                        erroneous_output,
                        fieldnames=reader.fieldnames,
                        dialect=csv_dialect,
                    )
                    erroneous_writer.writeheader()

                    for row in reader:
                        if row_matches_interest_values(row):
                            correct_writer.writerow(row)
                            matching_rows += 1
                        else:
                            erroneous_writer.writerow(row)
                            non_matching_rows += 1
            else:
                for row in reader:
                    if row_matches_interest_values(row):
                        correct_writer.writerow(row)
                        matching_rows += 1
                    else:
                        non_matching_rows += 1

    logger.warning(f'The matching rows were written to: {output_correct_path.name}')
    if write_erroneous:
        logger.warning(f'The non-matching rows were written to: {output_erroneous_path.name}')

    return {
        'output_correct_path': output_correct_path,
        'output_erroneous_path': output_erroneous_path,
        'matching_rows': matching_rows,
        'non_matching_rows': non_matching_rows,
        'write_erroneous': write_erroneous,
    }


# %%
if __name__ == '__main__':
    main()
