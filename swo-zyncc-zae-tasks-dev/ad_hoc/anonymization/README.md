# Anonymization

## What does this do

Replaces identifiable data with a hashed version to allow data to be reused for
regression testing. The anonymization is done via applying an md5 hash on unknown
strings or generating an IP using Faker for IPv4/IPv6 addresses and hostnames.
The generated mapping is then stored for reuse on the same values on future
occurrences.

The files are generated in the `/data/output/anonymization/` folder, keeping the
corresponding folder and file structure. Strings with identifiable information in
the filename are also directly replaced with the corresponding, previously
generated mapping.

## Structure

This consists of several scripts, with a direct dependency on raw data loading.
The following script files can be executed to perform the anonymization:

- `anonymize.py`: this generates anonymized version of the files and folders
  stored in the `data/input/` folder, and stores them in the
  `/data/output/anonymization/` folder. This can be run independently as a
  script. Running this script automatically deletes all contents of the
  `/data/output/anonymization/` folder before generating new anonymous files.
- `ignored_values.py`: contains a set of values which should not be anonymized 
- `manual_value_inputs.py`: contains a set of specific strings that should be
  replaced in all files, file and folder names. It is a good practice to place the
  Customer's company name and its variations before the anonymisation run. 
- `utils.py`: contains various methods to aid with the processing and
  subsequent anonymization of the evidence files in the data/input folder.
  

## Anonymization catalog

In order to specify which fields need to be anonymized, a specific anonymization catalog is used.
The structure of the catalog mimics the structure of the discovery catalog, as per the following
example (part of the full catalog in `anonymization/catalog.py`):

```python
ANONYMIZATION_CATALOG = {
    ...
    'cpu_queries': {
        'lms_cpuq': {
            'regexes': [
                regexes.PREFIXED_ANONYMIZATION.format(prefix=key)
                for key in [
                    r'Domain Name.*=',
                    r'Gateway.*=',
                    r'Host Name.*=',
                    r'IP Address.*=',
                    r'Machine Name.*=',
                    r'Name Server.*=',
                    r'Sub Netmask.*=',
                    r'System IP Address.*=',
                    r'UUID.*=',
                ]
            ],
        },
    },
    ...
}
```

In particular, the following fields are applicable to the catalog on a per file basis:

- `'models'`: this is a mapping of the models to use post-raw data loading to
  find additional fields to anonymize, mapped to a list of the model fields
  which need to be anonymized.
- `'regexes'`: this is used to indicate which anonymization regex to use to
  match specific lines in the file, in order to discover the values
  corresponding to the given mappings. The regex needs a capture group called
  `anonymize`, the value captured in that group will be anonymized.
- `'csv_column_names'` and `xlsx_column_names`: these are used for csv and xlsx
  files to indicate which columns have to be anonymized. All sheest inside the xlsx
  will be processed and anonymized. 


## Technical details

The `anonymize` process consists of several steps:

- Go through all of the evidence files in all evidence sets, generating mappings of all known fields to
  anonymize for each key according to the catalog.
- Additionally, if the mapping specifies the models, then also go through all of the loaded models and generate mappings
  for the target model fields.
- After the above process is complete, copy all evidence files from the input to the target directory and at the same
  time replacing all strings in the stored mappings with the corresponding obfuscated values in the contents of the file.
- Finally, go through the paths of all files and folders in the target directory, replacing instances of the mapped
  values with their corresponding obfuscated values.

Some additional notes:

- The `Anonymizer` class under `/anonymization/utils.py` has a specific seed for Faker (42). This should be
  manually changed when performing the anonymization on a new scenario.
- The scenarios (including expected results in some form) should be documented post anonymization properly
  (e.g. in the form of a README file in the root of the scenario).
- Specified manual values in `manual_value_inputs.py` are also considered separately, and separate mappings
  are generated for these.
- Values to ignore specified in `ignored_values.py` are values that should not be anonymized even if
  they appear in any of the models or regex patterns defined in the catalog.
- All files, regardless of whether they are evidence sets or not, are copied to the anonymization folder.
- The mapping process is "structure-aware", in the sense that punctuation signs and symbols are kept in
  the exact same position they appear in the original field to map. So e.g. `$` in `CDB$ROOT` could result
  in a mapping of `CDB$ROOT` : `ABC$DEFG`. Note that this is an example, and `CDB$ROOT` specifically is
  listed in `ignored_fields.py`.
