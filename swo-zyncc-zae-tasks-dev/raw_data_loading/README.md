# Raw data loading

## File structure

The processing of raw data is split based on evidence set type and evidence file
type. There is one directory for each evidence set type. Those directories
contain a `versions.py` file and a directory for each evidence file type
associated with that evidence set type. These evidence file directories contain
a task to process the evidence files, a catalog to describe how they should be
processed, and sometimes additional files to store regexes or specific processors.

## Evidence file types

Currently these types of evidence files are supported, each of which is processed
in a very different way:
- Plain text (txt)
- Comma-Separated Values (CSV)
- Microsoft Excel (XLSX)
- Extensible Markup Language (XML)

For plain text files the data is extracted from the files using regular
expressions (regex) to match specific parts of the files. The matched data is
then processed and stored in the database.

For CSV the data is parsed as CSV and can then mapped to specific models.
Other similar files like Tab-Separated Values (TSV) are also supported,
as long as the delimiter can be easily detected.

For Excel files data is extracted based on the name of the sheet, the rows on
which the (sub)headers appear, the names of the (sub)headers and the row where
the data starts.

For XML files XPath 1.0 queries are used to find the data to process. Since the
XML files are considered to be the raw data source the data is not extracted but
an XpathMatched object is created in the database when an XPath found matching
elements in an evidence file.

## Catalog structure

The entry for an evidence file in `discovery/catalog.py` contains the `format` of
the file and determines how it will be parsed and handled by the task.

Each catalog is a list of sections, each section is a dictionary. Each section must
at least have a `'name'`. Additionally, the following optional keys `'valid_if'`,
`'report_upto_here'`, `'versions'`, `'processor'`, and `'matchers'` are allowed.
Other required and optional keys depend on the format.

### Common keys

The `name` of a section is used for identification of a section and is sometimes
shown in reports. This is required for all sections and usually should be made unique
within a given catalog for easy referral.

The `valid_if` key is a function which is used to determine the success of a
section based on the status of its direct subsections (`matchers`), by default it
simply returns `True` (valid). Common options are: `all` to require all subsections
to be successful, `any` to require at least one to be successful, and
`raw_data_loading.validators.only_one` to require exactly one successful section.

The `report_upto_here` key is used when determining how deep the processing report
should be, if `report_upto_here` is `True` the subsections will not be reported.

The `versions` key can be used to mark sections to only be expected to be
successful if the data was gathered by a specific version of the tool used to gather it.
The result can be used to try to identify the version and check for consistency.

The `processor` key refers to a function which receives the matched data (different
per format) and should handle the storing of the raw data in the database.

The `matchers` key contains a list of more subsections which logically belong to
their parent. Exactly how these subsection get data is explained per format below.

For example:

```python
(
    {
        'name': 'Data from LCARS',
        'valid_if': all,
        'report_upto_here': True,
        'versions': [
            versions.LCARS,
            versions.TCARS,
        ],
        'matchers': [
            {
                'name': 'Model from LCARS',
                'processor': processors.save_model,
            },
            {
                'name': 'Name from LCARS',
                'processor': processors.save_name,
            },
        ],
    },
)
```

### Catalog for txt

Sections must have a `regex` key which contains a regex pattern to match data in the file.
When the `regex` key is absent this implies that the full content will be passed to subsections.
If there is a match a dictionary with the matched named groups is passed to the processor.
If the section has `matchers` the text matched by a named group called `content` in the regex are
passed to those subsections, top-level sections always receive the entire file content as input.

For example:

```python
(
    {
        'name': 'Model from LCARS',
        'regex': r'Model: (?P<model>.*)',
        'processor': processors.save_model,
    },
)
(
    {
        'name': 'Holodeck section',
        'regex': r'^# Holodeck\n(?P<content>[\w\W]+?)\n# ',
        'matchers': [
            {
                'name': 'Captain Proton',
                'regex': r'Program: (?P<program>The Adventures of Captain Proton)',
                'processor': processors.save_program,
            },
        ],
    },
)
```

Regexes are case sensitive, and always get the `re.MULTILINE` flag to be able to match multiple lines.
The `re.DOTALL` flag is not used, so `.` will not match line endings. In order to match multiple lines
with any content you can use `[\w\W]+`. For all regexes used in sections and also inside processors
any content which should be captured should be in a named capturing group, this makes it clear that
the group is captured intentionally, and also how it is used in processors.

A regex can be split over multiple lines if it helps with readability, by wrapping it in brackets
and simply having each part as a separate string over multiple lines. Some regexes are split after each `\n`.
In some of these cases a `# prevent unwrap` comment is used to prevent the code formatter (i.e. `ruff`) from
unwrapping the multiple lines into a single line. Such comments do not refer to the regex itself.

For example:

```python
REGEX = (
    r'(?P<header>.+)\n'  # prevent unwrap
    r'(?P<format>[=\s]+)\n'
    r'(?P<body>[\w\W]+?)\n\n'
)
```

### Catalog for csv

When a CSV file is being processed a generator over the data is used, this can be exhausted only once.
Therefore the assumption is that only a single section in the catalog will match the file and process it.
The **first** section of the catalog can specify the optional keys `rows_to_skip` and `remove_empty` which
are used to get the header from the file. The `rows_to_skip` indicates the number of lines above the header
to ignore, and `remove_empty` (default `True`) can be set to `False` to include columns without a name.

Sections can specify a `header` key which is used to determine if the file matches by checking if these
mandatory headers are present. Without this key the section will not process the data, but it
can still have subsections which will be checked. To support multiple variations of a file where only columns are
named differently but should map to the same field the `mapping` key can be provided with a dictionary
of mapped header values. If the `mapping` is present this will be applied to the header before checking
the mandatory headers. The `ignored_columns` key can be provided (in addition to `mapping`) to mark
certain (unmapped) columns to be ignored, because an error will be raised if any of the present columns
are not mapped.

For example:

```python
{
    'name': 'Model from LCARS',
    'rows_to_skip': 9,
    'remove_empty': True,
    'header': ['model'],
    'mapping': {'Model': 'model'},
    'ignored_columns': ['Holodeck programs'],
    'processor': partial(
        processors.process_csv_rows,
        model_class=library.Lcars,
    ),
}
```

### Catalog for xlsx

Sections that want to process data need to specify a `sheet_name`, this can either be the
name or index of a sheet in the workbook. These sections also have to specify `header_rows`
with a list of row indices which make up the header. The `skiprows` key can be used to indicate
which rows after the header need to be skipped over (e.g. to ignore rows with formulas).

The `required_sheet` key (default `True`) can be used to indicate the severity of a sheet not
being found, by setting this to `False` the impact will be lower if not found.

Similar to the csv catalog the `header` key (here optional) can be used to check for mandatory headers
and the `mapping` key can be used to apply a mapping to the header before checking mandatory headers
and processing.

For example:

```python
{
    'name': 'Model from LCARS',
    'sheet_name': 'Models',
    'header_rows': [1],
    'skiprows': [2, 3],
    'header': ['model'],
    'mapping': {
        'Model': 'model',
    },
    'processor': partial(
        processors.process_xlsx_data,
        model_class=library.Lcars,
    ),
}
```

In case of tables with multiple header rows, columns for which the a header row is empty but
follows any column which does have a value for that row it gets assigned the same value,
the mapping needs to include the name of the preceding header column.

For example:

|          |            |            |
| -------- | ---------- | ---------- | 
|          | **Ship**   |            |
| **Name** | **Domain** | **Rank**   |
| Bashir   | Infirmary  | Lieutenant |
| Crusher  | Sickbay    | Commander  |

```python
'mapping': {
    ('', 'Name'): 'name',
    ('Ship', 'Domain'): 'ship_domain',
    ('Ship', 'Rank'): 'rank'
},
```

### Catalog for xml

There are two ways in which an xml section can match content and save the results.
Each section must have the `xpath` key which is used to find matching elements in the xml tree.
All XPaths in the catalog must be absolute paths from the root of the tree.

A section can either have a `code` or `processor` key. If a `processor` is used all
elements matching the XPath are given to the processor which can save the raw data.
If a section has a `code` the XPath will only check if it has at least one match, instead of
finding all matching elements, if a match exists a `XpathMatched` raw data model will be
save with the `code` field set to the value provided in the section.

For example:

```python
(
    {
        'name': 'Model from LCARS',
        'xpath': '/MODEL[@name]',
        'processor': partial(
            processors.process_xpath_elements,
            model=library.Lcars,
            mapping={
                'name': 'model',
            },
        ),
    },
)
{
    'name': 'Model from LCARS',
    'xpath': '/MODEL[@name]',
    'code': 'lcars_model',
}
```

## Deduplication

After all raw data has been loaded the data is deduplicated. Deduplication
combines raw data objects which are identical and from the same evidence set.
There are several raw data models for which deduplication has been disabled,
this has been done by setting the models `__deduplicate__` attribute to `False`.
For those models not only the fields of the object are what makes them unique,
but also related raw data objects.

When a group of objects is deduplicated all but one of them is deleted. All
relations which pointed to one of those deleted are updated to point to the
object which is kept.

Finally the relations are also deduplicated, any relations which are duplicates
are discarded (with one being kept).

## Column Mappings, Ignored Columns, and Mandatory Headers (CSV and XLSX files)

There are default mechanisms in place that can be used on the data prior to handing
it off to the processor. These mechanisms are as follows:

### Mandatory Headers

The default mechanism for enforcing mandatory headers can be used by including a list
of column headers in the catalog under the `'header'` key. If there is a column mapping
defined then the mechanism will apply this to the headers before comparing it to the 
mandatory columns. During this process any mapped headers will be renamed for the comparison
and any unmapped headers will remain as they were. As such, if you have a column mapping
defined, as outlined in the section below, then your `'header'` should contain any
mandatory headings *after* they have been mapped/renamed. If there is no `'mapping'` key
in the section, then you should use the headers as they appear in the data.

### Column Mappings and Ignored Columns

The default mechanism for performing a column mapping and dropping ignored columns is optional, 
but can be used by including a `'mapping'` dict and, if required, a list of `'ignored_columns'` as 
shown in the sample at the end of this section. If this mechanism is used it will perform
the following operations:
- Check for unmapped/unknown columns. If it finds any columns that are not defined
  in either `'mapping'` or the `'ignored_columns'` list it will raise an error.
- Check for duplicate mapped columns. If the data contains more than one column
  that would get renamed/mapped to the same name, then it will raise an error.
  For example, if the `'mapping'` contained two different localisations of the same field (see example below)
  and the data also contained both `'Organisation'` and `'Organization'` headers,
  that would result in an error.
      ```python
      {
          'Organisation': 'organisation',
          'Organization': 'organisation',
      }
      ```
- The mapping will be applied and the columns will be renamed, but if any `'mapping'` columns (keys)
  are not present in the data this will *not* raise an error. I.e. mapped columns are *not
  treated as mandatory columns*.
- Any column that is in the list of `'ignored_columns'` will be excluded from the data.
- The data, now with the columns renamed and the `'ignored_columns'` removed, will be
  passed to the processor function. Any further checks or processing that is required
  for the data can be done there, as usual.

The keys of the `'mapping'` dictionary are the column names as they may appear in the data and the values
are usually the target attribute of the raw data model where the data will be stored.
The `'ignored_columns'` list should be a list of column headers as they appear in the data 
*before applying the mapping* and their purpose is to maintain a list of *known* columns that we don't
need to use, but have encountered before. This way, when we encounter columns/headers we have never seen
before, we can raise them in an error.

For example: 

CSV sample
```csv
Hostname,IP Address,Server Room No.,Server Rack No.
crusher,192.168.0.5,123,456
bashir,192.168.2.10,234,567
```

Catalog sample
```python
SECTIONS = [
    {
        'name': 'Example',
        'header': [
            # Notice that mandatory headers are using the post-mapping value
            'hostname',
        ],
        'mapping': {
            'Hostname': 'hostname',
            'IP Address': 'ip_address',
        },
        'ignored_columns': [
            # Notice that these use the pre-mapping name because they are not mapped
            'Server Room No.',
            'Server Rack No.',
        ],
        'processor': partial(
            processors.process_csv_rows,
            model_class=PHYSICAL_MACHINE_MODEL,
        ),
    },
]
```
