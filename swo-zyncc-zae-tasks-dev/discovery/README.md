# Discovery

## What does this do

The tasks in this section aim to create a clear overview of the structure of
the files in the run set. There is a separate task for identifying each
evidence file and evidence set in the input directory.

When this stage completes the database contains `EvidenceSet` objects, each of
those will `Contain` one or more `EvidenceFile` objects.

### Identifying an EvidenceFile

The entire input directory is searched for files matching one of the
regexes defined in the catalog. If a match is found the identified type of
evidence file and set, and some file metadata are stored in the `EvidenceFile`
object. In most cases such a regex simply looks for a file name or files
ending with specific text. For example:

```python
r"comps\.xml"
```

All files which do not match a regex are considered floating files.

### Grouping into an EvidenceSet

For each evidence set type a grouper function creates an evidence set path based
on the `EvidenceFile` path. This path is combined with the
evidence set type and the evidence file prefix (the prefix is explained in the
regex section below) into a key. For `EvidenceFile` objects where this key is
equal they belong to the same evidence set. An example of a grouper function
could be: 'The directory containing the evidence file', this would result in all
evidence files in the same directory, of the same type, and with the same prefix,
to be part of the same evidence set.

In some cases one `EvidenceSet` can have another parent `EvidenceSet`, if they
are nested in the file hierarchy, possible options are also defined in the catalog.

#### Metadata

Metadata files called `metadata.yml` in the run set provide additional info for
`EvidenceSets`. All `metadata.yml` files directly in the directory of an `EvidenceSet`
and all directories higher up are considered. The closest metadata file wins if
there are multiple values for the same metadata key.

The metadata file contains information about how, from whom, and when the data set
was received, how the data was collected and who handled the received data. Data
from the `metadata.yml` is added to the `DataSet` object. For example:

```yaml
received:
  filename: evidence.zip
  from: Client 1
  date: 2018-04-05
  method: e-mail

collection:
  id: bashir
  method: power_cli
  name: Power CLI
  version: 3.4.5

data_handler: Me
```

For Workflow file metadata, `data_extraction` stores how each file was received in
`received.files`, using the upload date, uploader and transfer method. The received
data overview shows them as `Date Received`, `Received From` and `Source`. The
closest `metadata.yml` that lists a file, matched by its path, is used and
metadata files higher up fill the gaps. The date, sender and method of a
directory are only stored when all its files agree.

## File structure

Most files here are tasks that handle a specific part of file discovery and
identification. The `grouper.py` specifies the key functions used to group
evidence files into evidence sets. The `catalog.py` contains the information
about which evidence set types are recognised, the evidence files which they
contain, how those evidence files can be recognised, and how the data in the
evidence files should be loaded.

## Catalog structure

The catalog is a dictionary where each key is an evidence set type, and the
value is another dictionary describing its contents. The `'grouper'` key has one
of the grouper functions as value, which defines how evidence files are grouped
into distinct evidence sets. The `'allowed_subsets'` key has a list of other
evidence set type names as value, those evidence set types can appear inside
this one. Finally the `'evidence_files'` key has a dictionary as value, each of
its keys is an evidence file type and the value yet another dictionary. The
`'required'` key can be set to `False` if a file is not required for an evidence
set to be valid. The `'regex'` is used to identify if found files are of this
type. The `'catalog'` contains the raw data loading catalog for this evidence
file type. For example:

```python
{
    'enterprise': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'medbay': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-crusher\.txt'),
            },
            …
        },
    },
    …
}
```

### Evidence file regex

The regex pattern defined in the catalog must match the entire evidence file name
to be considered a match. The `IgnorecaseLazyRegex` class ensures the matching ignores
case.

Note that the regex in the example above also contains a named capturing group called
'prefix', e.g. `(?P<prefix>…)`. Patterns can include this group, if anything is
captured by this group it will be stored as the `EvidenceFile.prefix`, this
is part of the key used for grouping evidence files into evidence sets.

For example, with a filename `beverly-crusher.txt` and the pattern from the example above
the prefix will be `beverly`. If a directory containing that file also contained
`wesley-crusher.txt`, it would get the prefix `wesley`, so they would not belong
to the same evidence set due to the different prefixes.
