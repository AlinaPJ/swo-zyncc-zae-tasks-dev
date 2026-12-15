# %%
# General Regex


# File Info

SORTED_FILES = r'^Sorted Files=\s*(?P<value>\d+)'

PROCESSED_FILES_UNIX = r'(?P<unix_files>Sorted Files=[\w\W]+)'

PROCESSED_UNIX_FILES = r'Processing file \d+ path=(?P<path>.*)\nProcessing file \d+ name=(?P<name>.*)'

LISTING_FILE_UNIX = r'Processing file \d+ path=(?P<path>.*)\nProcessing file \d+ name=(?P<name>.*)\n.*\n\[LISTING_\]\ntotal (?P<total>\d+)\n(?P<listing_info>[\w\W]+?)\[LISTING_\]'

SUCCESSFUL_SCRIPT_RUN_UNIX = r'(?P<successful_run>the Oracle Fusion Middleware Usage Measurement Script finished successfully.|The (Oracle )?Collection tool has finished)'

PROCESSED_FILES_WINDOWS = r'(?P<windows_files>^\AProcessing file[\w\W]+)'

FILE_NAME_WINDOWS = r'^(Processing file|Error processing file) \d+ (?P<file_name>.*)'

LISTING_FILE_WINDOWS = r'.+\n.+\n\[LISTING_TAG_BEGIN\]\n(?P<listing_info>[\w\W]+?)\[LISTING_TAG_END\]'

# Catching lines that may appear in the output file based on the Fusion MW Script

TAR_UP_UNIX = r'Tar up +(?P<tar_up>.*)'

GETTING_TIMESTAMP_FOR_UNIX = r'Getting Timestamp for +(?P<getting_timestamp_for>.*)'

TAIL_UNIX = r'Tail +(?P<tail>.*)'

COPYING_FILE_UNIX = r'Copying File +(?P<copying_file>.*)'

LISTING_DIRECTORY_WINDOWS = r'Listing directory +(?P<listing_directory>.*)'

ZIP_UP_WINDOWS = r'Zip up +(?P<zip_up>.*)'

GETTING_TIMESTAMP_FOR_WINDOWS = r'Getting Timestamp for +(?P<getting_timestamp_for>.*)'

TAIL_WINDOWS = r'Tail +(?P<tail>.*)'

COPYING_FILE_WINDOWS = r'Copying File +(?P<copying_file>.*)'
