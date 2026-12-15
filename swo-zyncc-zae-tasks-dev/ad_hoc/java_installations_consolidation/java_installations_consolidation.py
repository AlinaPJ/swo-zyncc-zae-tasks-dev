# %%
import logging

import pandas

from taskrunner.consts import settings

from raw_data_loading import utils

logger = logging.getLogger('zae')

# Change the below variables to the appropriate value before running
# ensure it ends with a slash
path_relative_to_input = ''


# %%
def main():
    # The directory containing the original files
    directory = settings.input_path / path_relative_to_input

    # The consolidated DataFrame
    consolidated_data = None

    # Read each file in the directory
    for file_path in directory.iterdir():
        if file_path.suffix.lower() == '.csv' and '-java-installations_' in file_path.name:
            try:
                file_encoding = utils.determine_encoding(file_path)
                # Read CSV file starting from third line, specify separator ';', and add the column 'Source_file'
                data = pandas.read_csv(
                    file_path,
                    sep=';',
                    quotechar='"',
                    names=[
                        'Server_Name',
                        'Java_Installation_Path',
                        'Collection_Date',
                        'Collection_Type',
                        'Java_Version',
                    ],
                    encoding=file_encoding,
                    dtype=str,
                )
                data['Source_file'] = file_path.name

                if consolidated_data is None:
                    consolidated_data = data
                else:
                    consolidated_data = pandas.concat([consolidated_data, data], ignore_index=True)
            except Exception as error:
                logger.warning(f'Error reading file {file_path.name}: {error}')

    # New header
    new_header = [
        'Server_Name',
        'Java_Installation_Path',
        'Collection_Date',
        'Collection_Type',
        'Java_Version',
        'Source_file',
    ]

    # Save the consolidated DataFrame with the new header
    consolidated_data.columns = new_header

    # remove rows we're not interested in
    consolidated_data = consolidated_data.drop(
        consolidated_data[consolidated_data['Server_Name'].astype(str).str.startswith('Java script version: ')].index,
    )
    consolidated_data = consolidated_data.drop(
        consolidated_data[consolidated_data['Server_Name'].astype(str).str.startswith('Date and Time: ')].index,
    )
    consolidated_data = consolidated_data.drop(
        consolidated_data[consolidated_data['Server_Name'].astype(str).str.startswith('Detected OS specs: ')].index,
    )
    consolidated_data = consolidated_data.drop(
        consolidated_data[consolidated_data['Server_Name'].astype(str).str.startswith('Detected OS type')].index,
    )
    consolidated_data = consolidated_data.drop(
        consolidated_data[consolidated_data['Server_Name'].astype(str).str.startswith('Server_Name')].index,
    )

    # write dataframe to excel file
    consolidated_data.to_excel(
        settings.output_path / 'java_file_path_consolidated.xlsx',
        index=False,
    )


# %%
if __name__ == '__main__':
    new_file = main()

    logger.warning('The consolidated file was saved as: java_file_path_consolidated.xlsx')
